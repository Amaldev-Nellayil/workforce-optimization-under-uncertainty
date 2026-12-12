
import pandas as pd
import numpy as np
import gurobipy as gp
from gurobipy import GRB
from pathlib import Path


# ============================================================
# 1. COMMON PARAMETERS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

days = [
    "Sunday", "Monday", "Tuesday", "Wednesday",
    "Thursday", "Friday", "Saturday"
]

operating_hours = {
    "Sunday": (7, 24),
    "Monday": (7, 24),
    "Tuesday": (7, 24),
    "Wednesday": (7, 24),
    "Thursday": (7, 24),
    "Friday": (7, 14),
    "Saturday": (20, 24)
}

target_occupancy = 0.80
shrinkage = 0.30

effective_capacity = target_occupancy * (1 - shrinkage)

weekly_fte_hours = 40


# ============================================================
# 2. SHIFT DEFINITIONS
# ============================================================

shift_timings = {
    "A": (7, 15),
    "B": (12, 20),
    "C": (16, 24),
    "D": (7, 12),
    "E": (10, 14),
    "F": (13, 17),
    "G": (15, 19),
    "H": (18, 22),
    "I": (20, 24),
    "J": (7, 14)
}


# Model 1: Predominantly long shifts

allowed_shifts_1 = {
    "Sunday": ["A", "B", "C"],
    "Monday": ["A", "B", "C"],
    "Tuesday": ["A", "B", "C"],
    "Wednesday": ["A", "B", "C"],
    "Thursday": ["A", "B", "C"],
    "Friday": ["J"],
    "Saturday": ["I"]
}


# Model 2: Predominantly short shifts

allowed_shifts_2 = {
    "Sunday": ["D", "E", "F", "G", "H", "I"],
    "Monday": ["D", "E", "F", "G", "H", "I"],
    "Tuesday": ["D", "E", "F", "G", "H", "I"],
    "Wednesday": ["D", "E", "F", "G", "H", "I"],
    "Thursday": ["D", "E", "F", "G", "H", "I"],
    "Friday": ["D", "E"],
    "Saturday": ["I"]
}


# Model 3: Mixed-duration shifts

allowed_shifts_3 = {
    "Sunday": list(shift_timings),
    "Monday": list(shift_timings),
    "Tuesday": list(shift_timings),
    "Wednesday": list(shift_timings),
    "Thursday": list(shift_timings),
    "Friday": ["D", "E", "J"],
    "Saturday": ["I"]
}


# ============================================================
# 3. CREATE STAFFING REQUIREMENTS
# ============================================================

def create_staff_demands(staffing_requirements, column):

    lookup = staffing_requirements.set_index(
        ["weekday", "hour"]
    )[column]

    if not lookup.index.is_unique:
        raise ValueError("Duplicate weekday-hour combinations.")

    staff_demands = {}

    for d in days:
        for h in range(*operating_hours[d]):

            requirement = lookup.loc[(d, h)]

            if not np.isfinite(requirement) or requirement < 0:
                raise ValueError(
                    f"Invalid staffing requirement: {d}, {h}"
                )

            staff_demands[d, h] = int(np.ceil(requirement))

    return staff_demands


# ============================================================
# 4. WORKFORCE OPTIMIZATION FUNCTION
# ============================================================

def optimize_workforce(
    model_name,
    shift_timings,
    allowed_shifts,
    staff_demands
):

    # Create a fresh Gurobi model

    model = gp.Model(model_name)

    model.Params.OutputFlag = 0

    shifts = list(shift_timings)

    # Shift cost: normalized agent-hours

    cost = {
        s: shift_timings[s][1] - shift_timings[s][0]
        for s in shifts
    }

    # Sparse indexing

    valid_shifts = [
        (d, s)
        for d in days
        for s in allowed_shifts[d]
    ]

    # Decision variables

    staffing_schedule = model.addVars(
        valid_shifts,
        lb=0,
        vtype=GRB.INTEGER,
        name="day_shift_variables"
    )

    # Objective function

    model.setObjective(
        gp.quicksum(
            staffing_schedule[d, s] * cost[s]
            for d, s in staffing_schedule
        ),
        GRB.MINIMIZE
    )

    # Hourly coverage constraints

    for d, h in staff_demands:

        model.addConstr(
            gp.quicksum(
                staffing_schedule[d, s]
                for s in allowed_shifts[d]
                if shift_timings[s][0] <= h < shift_timings[s][1]
            ) >= staff_demands[d, h],
            name=f"coverage_{d}_{h}"
        )

    # Model structure

    model.update()

    num_variables = model.NumVars
    num_constraints = model.NumConstrs
    num_nonzeros = model.NumNZs

    # Optimize

    model.optimize()

    if model.Status != GRB.OPTIMAL:
        status = model.Status
        model.dispose()

        raise RuntimeError(
            f"{model_name}: No optimal solution. Status: {status}"
        )

    # Initialize output dataframes

    schedule_shift_table = pd.DataFrame(
        0, index=days, columns=shifts
    )

    schedule_table = pd.DataFrame(
        0, index=days, columns=range(7, 24)
    )

    excess_schedule_table = pd.DataFrame(
        0, index=days, columns=range(7, 24)
    )

    required_staffing_table = pd.DataFrame(
        0, index=days, columns=range(7, 24)
    )

    # Extract optimal shift assignments

    weekly_sum = 0

    for d, s in staffing_schedule:

        assigned_agents = int(
            round(staffing_schedule[d, s].X)
        )

        weekly_sum += assigned_agents

        schedule_shift_table.loc[d, s] = assigned_agents

    # Calculate hourly scheduled staffing

    for d, h in staff_demands:

        schedule_table.loc[d, h] = sum(
            schedule_shift_table.loc[d, s]
            for s in allowed_shifts[d]
            if shift_timings[s][0] <= h < shift_timings[s][1]
        )

        required_staffing_table.loc[d, h] = staff_demands[d, h]

    # Calculate excess staffing

    for d, h in staff_demands:

        excess_schedule_table.loc[d, h] = (
            schedule_table.loc[d, h]
            - staff_demands[d, h]
        )

    # ========================================================
    # 5. CALCULATE PERFORMANCE METRICS
    # ========================================================

    scheduled_agent_hours = float(model.ObjVal)

    required_agent_hours = sum(staff_demands.values())

    excess_agent_hours = sum(
        max(excess_schedule_table.loc[d, h], 0)
        for d, h in staff_demands
    )

    understaffed_intervals = sum(
        schedule_table.loc[d, h] < staff_demands[d, h]
        for d, h in staff_demands
    )

    staffing_coverage = (
        (len(staff_demands) - understaffed_intervals)
        / len(staff_demands)
    ) * 100

    schedule_efficiency = (
        required_agent_hours / scheduled_agent_hours * 100
        if scheduled_agent_hours > 0 else np.nan
    )

    excess_staffing_percentage = (
        excess_agent_hours / scheduled_agent_hours * 100
        if scheduled_agent_hours > 0 else np.nan
    )

    average_shift_duration = (
        scheduled_agent_hours / weekly_sum
        if weekly_sum > 0 else np.nan
    )

    peak_scheduled_agents = schedule_table.max().max()

    fte_equivalents = scheduled_agent_hours / weekly_fte_hours

    minimum_headcount_bound = int(np.ceil(fte_equivalents))

    effective_workload_capacity = (
        schedule_table * effective_capacity
    )

    # Basic consistency checks

    assert np.isclose(
        schedule_table.sum().sum(),
        scheduled_agent_hours
    )

    assert understaffed_intervals == 0

    assert np.isclose(
        required_agent_hours + excess_agent_hours,
        scheduled_agent_hours
    )

    # Preserve results

    results = {
        "model_name": model_name,
        "cost": scheduled_agent_hours,
        "required_agent_hours": required_agent_hours,
        "excess_agent_hours": excess_agent_hours,
        "excess_staffing_percentage": excess_staffing_percentage,
        "schedule_efficiency": schedule_efficiency,
        "weekly_shift_assignments": weekly_sum,
        "average_shift_duration": average_shift_duration,
        "peak_scheduled_agents": peak_scheduled_agents,
        "staffing_coverage": staffing_coverage,
        "understaffed_intervals": understaffed_intervals,
        "fte_equivalents": fte_equivalents,
        "minimum_headcount_bound": minimum_headcount_bound,
        "num_variables": num_variables,
        "num_constraints": num_constraints,
        "num_nonzeros": num_nonzeros,
        "schedule_shift_table": schedule_shift_table,
        "schedule_table": schedule_table,
        "required_staffing_table": required_staffing_table,
        "excess_schedule_table": excess_schedule_table,
        "effective_workload_capacity": effective_workload_capacity
    }

    model.dispose()

    return results


# ============================================================
# 6. COMPARISON TABLE FUNCTION
# ============================================================

def create_comparison(model_results):

    comparison = pd.DataFrame.from_dict(
        {
            name: {
                "Decision variables": result["num_variables"],
                "Coverage constraints": result["num_constraints"],
                "Nonzero coefficients": result["num_nonzeros"],
                "Scheduled agent-hours": result["cost"],
                "Required agent-hours": result["required_agent_hours"],
                "Excess agent-hours": result["excess_agent_hours"],
                "Excess staffing (%)": result["excess_staffing_percentage"],
                "Schedule efficiency (%)": result["schedule_efficiency"],
                "Shift assignments": result["weekly_shift_assignments"],
                "Average shift duration": result["average_shift_duration"],
                "Peak scheduled agents": result["peak_scheduled_agents"],
                "Staffing coverage (%)": result["staffing_coverage"],
                "Understaffed intervals": result["understaffed_intervals"],
                "FTE equivalents": result["fte_equivalents"],
                "Headcount lower bound": result["minimum_headcount_bound"]
            }
            for name, result in model_results.items()
        },
        orient="index"
    )

    return comparison.round(2)


# ============================================================
# 7. EXPORT OPTIMIZATION RESULTS
# ============================================================

def export_results(results, output_dir):

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    tables = [
        "schedule_shift_table",
        "schedule_table",
        "required_staffing_table",
        "excess_schedule_table",
        "effective_workload_capacity"
    ]

    for table in tables:

        results[table].to_csv(
            output_dir / f"{table}.csv",
            index_label="weekday"
        )


# ============================================================
# 8. RUN ALL OPTIMIZATION EXPERIMENTS
# ============================================================

def main():

    staffing_requirements = pd.read_parquet(
        BASE_DIR / "Data" / "staffing_requirements.parquet"
    )

    # Create the three staffing policies

    staff_demands_mean = create_staff_demands(
        staffing_requirements,
        "required_agents_mean"
    )

    staff_demands_p90 = create_staff_demands(
        staffing_requirements,
        "required_agents_p90"
    )

    staff_demands_p95 = create_staff_demands(
        staffing_requirements,
        "required_agents_p95"
    )

    # --------------------------------------------------------
    # Experiment 1: Compare shift structures using P95
    # --------------------------------------------------------

    model_1_results = optimize_workforce(
        "model_1_p95",
        shift_timings,
        allowed_shifts_1,
        staff_demands_p95
    )

    model_2_results = optimize_workforce(
        "model_2_p95",
        shift_timings,
        allowed_shifts_2,
        staff_demands_p95
    )

    model_3_results = optimize_workforce(
        "model_3_p95",
        shift_timings,
        allowed_shifts_3,
        staff_demands_p95
    )

    shift_model_results = {
        "Model 1": model_1_results,
        "Model 2": model_2_results,
        "Model 3": model_3_results
    }

    shift_comparison = create_comparison(
        shift_model_results
    )

    # Labor-hour reduction relative to Model 1

    baseline_cost = model_1_results["cost"]

    shift_comparison["Labor-hour reduction (%)"] = (
        (baseline_cost - shift_comparison["Scheduled agent-hours"])
        / baseline_cost * 100
    ).round(2)

    print("\nSHIFT STRUCTURE COMPARISON - P95\n")
    print(shift_comparison.T.to_string())

    # --------------------------------------------------------
    # Experiment 2: Compare staffing policies using Model 3
    # --------------------------------------------------------

    mean_results = optimize_workforce(
        "model_3_mean",
        shift_timings,
        allowed_shifts_3,
        staff_demands_mean
    )

    p90_results = optimize_workforce(
        "model_3_p90",
        shift_timings,
        allowed_shifts_3,
        staff_demands_p90
    )

    # Reuse the already optimized P95 solution

    p95_results = model_3_results

    policy_results = {
        "Mean": mean_results,
        "P90": p90_results,
        "P95": p95_results
    }

    policy_comparison = create_comparison(
        policy_results
    )

    mean_cost = mean_results["cost"]

    policy_comparison["Additional agent-hours vs Mean"] = (
        policy_comparison["Scheduled agent-hours"] - mean_cost
    )

    if mean_cost > 0:

        policy_comparison["Additional cost vs Mean (%)"] = (
            (policy_comparison["Scheduled agent-hours"] - mean_cost)
            / mean_cost * 100
        ).round(2)

    print("\nSTAFFING POLICY COMPARISON - MODEL 3\n")
    print(policy_comparison.T.to_string())

    # --------------------------------------------------------
    # Export all results
    # --------------------------------------------------------

    output_dir = BASE_DIR / "Results" / "Optimization"

    for result in shift_model_results.values():

        export_results(
            result,
            output_dir / "Shift_Comparison" / result["model_name"]
        )

    for policy, result in policy_results.items():

        export_results(
            result,
            output_dir / "Policy_Comparison" / policy
        )

    shift_comparison.to_csv(
        output_dir / "shift_comparison.csv"
    )

    policy_comparison.to_csv(
        output_dir / "policy_comparison.csv"
    )

    print(f"\nResults saved to:\n{output_dir}")

    return {
        "shift_model_results": shift_model_results,
        "policy_results": policy_results,
        "shift_comparison": shift_comparison,
        "policy_comparison": policy_comparison
    }


if __name__ == "__main__":
    results = main()
