# Workforce Optimization Under Demand Uncertainty

### A Banking Call Centre Case Study

**Project status (December 12, 2026):** Statistical demand analysis, workload-based staffing estimation, and scenario-based integer shift optimization completed in the author's reported analysis.

**Research focus:** Operations Research, Decision Science, and mathematical workforce optimization.

**Model boundary:** Aggregate shift coverage and economic scenario comparisons; not individual employee rostering, integrated stochastic programming, or a queueing-based service-level model.

## 1. The Business Problem

Imagine being asked the following question by a bank's operations manager:

*How many customer service agents should we schedule throughout the week to meet customer demand without unnecessarily increasing staffing costs?*

At first, this might seem like a straightforward calculation. Examine historical call volumes, estimate how many calls an agent can handle, and determine the number of agents required.

However, there's an important complication: **customer demand is uncertain.**

Call volumes fluctuate throughout the day, between weekdays, and even between otherwise similar periods. Scheduling based only on average demand could leave the bank short of capacity during busy periods, potentially increasing waiting times and customer abandonment. On the other hand, planning for unusually high demand at every hour could result in significant excess capacity.

The challenge is therefore not simply predicting how many calls will arrive. It is understanding how uncertainty affects staffing decisions and the trade-offs involved.

This project approaches that problem using historical operational data, statistical analysis, probabilistic demand estimation, and integer linear optimization.

**What changed after initial demand analysis?** The project moved beyond estimating how many agents each hour might require, toward deciding which *shift structures* can deliver that coverage, how different demand-protection policies compare, and when their additional cost might be justified.

**The objective is to develop a quantitative decision-support framework, not to assume that the historical bank was necessarily understaffed or operating inefficiently.**

## 2. Understanding the Data

The analysis uses the [Anonymous Bank Call Centre Dataset](https://seelab.net.technion.ac.il/data/) from the Technion SEE Lab, containing telephone banking records from 1999.

[Monthly dataset downloads - University of Bern](https://www.math-stat.unibe.ch/studium/skripten_und_lehrmaterial/datensaetze_imsv/callcenter/index_ger.html)

The records describe the progression of customer calls through an automated response system (VRU), potentially into a queue, and eventually to a human agent or another outcome.

### The first challenge: What actually counts as demand?

One of the earliest lessons was that **the number of incoming calls is not necessarily the number of calls requiring human agents.**

Some customers complete their interactions through the automated system. Others enter a queue but abandon their calls before being served.

If I counted only successfully served calls, I could underestimate demand for human assistance. If I counted every incoming call, I could overestimate it.

I therefore distinguished three analytical populations:

- **Genuine incoming calls:** Incoming call attempts excluding records classified as `PHANTOM`.
- **Human-agent demand:** Successfully served calls (`AGENT`) and qualifying abandoned calls (`HANG`) with recorded positive queue time.
- **Served demand:** Calls successfully handled by human agents.

The analysis uses the VRU exit timestamp as a proxy for the arrival of demand into the human-service process.

### The second challenge: Preparing reliable data

Working with historical operational records introduced several data-quality questions.

I investigated negative recorded durations, timestamp inconsistencies, midnight transitions, missing values, and the meaning of placeholder timestamps.

An important lesson was that unusual values are not necessarily incorrect values.

For instance, a service duration extending beyond a documented field length might still represent a legitimate call. Similarly, changing an apparently incorrect timestamp without understanding its relationship with queue and service records could introduce new inconsistencies.

Rather than automatically correcting or deleting unusual observations, I investigated their implications and documented the cleaning assumptions.

The initial validation work was subsequently converted into reusable Python functions for loading, validating, and preparing multiple monthly datasets.

## 3. From Historical Calls to Probabilistic Demand Estimates

After defining the relevant analytical population, I aggregated human-agent demand into hourly intervals and investigated how demand varied by weekday and hour.

### Historical Demand Patterns

![Average Hourly Demand by Weekday](Figures/average_hourly_demand_by_weekday.png)

*Average hourly human-agent demand across weekdays, based on historical observations.*

![Average Hourly Demand by Time of Day](Figures/average_hourly_demand_by_time_of_day.png)

*Overall average hourly demand profile.*

These patterns demonstrate why a uniform staffing assumption may be inappropriate across different periods of the week.

The next question was:

**How much demand should the bank prepare for when the future is uncertain?**

Using the historical mean alone would provide an estimate of typical demand, but it wouldn't directly express the risk of unusually busy periods.

I therefore explored several approaches to estimating demand percentiles:

1. Empirical historical percentiles.
2. Poisson distribution.
3. Negative Binomial distribution.
4. A hybrid Negative Binomial approach with empirical-percentile fallback.

The Poisson distribution was a natural starting point for count data. However, many weekday-hour groups exhibited overdispersion, with observed variance exceeding the mean. This motivated investigating the Negative Binomial distribution rather than relying on Poisson assumptions throughout.

### Evaluating the estimates

Instead of selecting a model purely because it fit historical observations, I evaluated how its estimates performed on subsequent months.

The evaluation followed a chronological approach:

- **January–February:** Initial model development.
- **March:** Model comparison using predictive coverage and pinball loss.
- **January–March:** Refitting the selected methodology.
- **April:** Subsequent out-of-sample evaluation.

The hybrid approach was retained for workforce planning.

During April's modeled operating hours:

| Demand estimate | Hourly demand coverage |
|---|---:|
| Hybrid P90 | 90.69% |
| Hybrid P95 | 93.87% |

These results measure how often observed hourly demand remained within the estimated demand threshold.

**They do not mean that 90.69% or 93.87% of customers received service within a particular waiting-time target.**

## 4. Translating Demand into Workload

Call volumes alone cannot determine staffing requirements.

Handling 20 short calls may require far less employee time than handling 20 complicated calls. Therefore, demand must be combined with expected service duration.

I investigated how service durations varied by call type, customer priority, month, and weekday-hour combinations.

Three estimation methods were compared:

- Model A: Overall historical mean service duration.
- Model B: Historical weekday-hour mean service duration.
- Model C: Call-type composition-weighted service duration.

The methods were evaluated against April served-call workload using error metrics including MAE, RMSE, WAPE, and mean signed prediction error.

The weekday-hour mean methodology was retained based on its comparative performance, using an overall historical mean as a fallback where necessary.

Estimated workload was calculated as:

**Workload (agent-hours) = Predicted call demand × Expected service duration (seconds) / 3,600**

This allowed me to create three workload planning scenarios based on mean, P90, and P95 demand estimates.

## 5. The Trade-off: How Much Capacity Should We Prepare For?

One of the most interesting results emerged when comparing the P90 and P95 workload scenarios.

A higher planning percentile offers greater protection against unusually busy periods, but it also increases the amount of capacity being planned.

For April's modeled operating hours:

| Metric | P90 scenario | P95 scenario |
|---|---:|---:|
| Estimated workload shortfall (agent-hours) | 83.83 | 48.74 |
| Estimated excess workload (agent-hours) | 789.47 | 1,028.93 |

### Visualizing the Planning Trade-off

![P90 vs P95 Workload Trade-off](Figures/p90_p95_workload_tradeoff.png)

*Comparison of modeled workload shortfall and excess workload across April operating hours. These represent planning scenarios, not actual staffing outcomes.*

Moving from P90 to P95:

- Reduced estimated workload shortfall by **41.85%**.
- Increased estimated excess workload by **30.33%**.

This illustrates a fundamental decision-making trade-off.

Preparing for higher demand reduces the likelihood and magnitude of workload shortfalls, but may result in considerably more planned capacity.

Neither scenario is automatically the better choice.

Determining which is preferable requires understanding the consequences of insufficient capacity, the costs of additional staffing, and the organization's service objectives.

These are modeled workload comparisons, not actual financial savings, staffing outcomes, or guaranteed customer service levels.

## 6. Estimating Workforce Capacity

The next step was to translate estimated workload into preliminary staffing requirements.

I investigated historical agent service activity by allocating recorded service intervals across the appropriate hours, including calls extending across hourly boundaries.

However, the dataset does not provide complete historical shift schedules or agent availability. Consequently, recorded busy time cannot be treated as a verified measure of agent occupancy.

For preliminary workforce planning, I used the following explicit assumptions:

| Parameter | Baseline assumption |
|---|---:|
| Target occupancy | 80% |
| Shrinkage | 30% |
| Effective capacity per scheduled agent-hour | 56% |

The effective capacity is calculated as:

**Effective capacity = Target occupancy × (1 - Shrinkage)**

Preliminary hourly staffing requirements can then be estimated by dividing the projected workload by effective capacity and rounding up to whole agents.

These assumptions are not claimed to be the historical bank's actual workforce parameters.

## 7. From Hourly Requirements to Feasible Shift Schedules

The earlier analysis produced **hourly staffing requirements**. But employees cannot realistically be scheduled as independent, freely adjustable hourly units: they are assigned to shifts that cover multiple consecutive hours. Shift overlap can create excess staffing even if the hourly targets are correctly estimated.

I formulated a **shift-coverage integer linear program (ILP)** using Gurobi. Its decision variables represent the number of assignments to each allowed shift template. The objective is to minimize total weekly scheduled agent-hours, subject to the hourly coverage requirements.

A simplified formulation is:

$$
\min \sum_{s \in S} h_s x_s
$$

subject to

$$
\sum_{s \in S} a_{ts} x_s \ge r_t \quad \forall t \in T,
\qquad x_s \in \mathbb{Z}_{\ge 0}.
$$

Here, $T$ is the set of 96 modeled weekly operating-hour intervals; $S$ is the set of permitted shift templates; $h_s$ is the duration of shift $s$; $a_{ts}$ indicates whether that shift covers hour $t$; and $r_t$ is the required number of scheduled agents in that hour. The optimization does **not** assign named employees to shifts or model individual rest, leave, and labor-rule constraints.

### Comparing three hypothetical shift structures

| Metric | Model 1: long shifts | Model 2: short shifts | Model 3: mixed durations |
|---|---:|---:|---:|
| Weekly scheduled agent-hours | 2,029 | 1,800 | **1,372** |
| Excess scheduled agent-hours | 856 | 627 | **199** |
| Schedule efficiency | 57.81% | 65.17% | **85.50%** |
| Weekly shift assignments | 258 | 426 | 258 |
| Modeled hourly requirements satisfied | 100% | 100% | 100% |

For the mixed-duration model, the reported formulation had **54 integer decision variables** and **96 coverage constraints**. All three shift structures satisfied the **same P95-based staffing requirements**.

![Weekly shift structure comparison](Figures/shift_structure_comparison.png)

*The shared 1,173 agent-hours of coverage requirements are distinguished from additional hours arising from the allowed shift structures. All figures are modeled, not observed bank schedules.*

Compared with the long-shift baseline, the mixed-duration model reduced modeled weekly scheduled agent-hours by **32.38%** and excess scheduled hours by **76.75%**. These are improvements **between hypothetical modeled shift designs**, not realized labor savings at the bank. Greater shift flexibility is only useful if the resulting shift templates are operationally permissible.

## 8. Choosing the Demand Protection Policy

Having chosen the mixed-duration structure, I optimized **three separate deterministic staffing scenarios**: Mean, P90, and P95 demand. They use the same type of shift model, but different hourly staffing requirements. This is a scenario comparison, **not an integrated stochastic or robust optimization model**.

The resulting schedules were compared retrospectively with estimated workload over **408 April operating-hour intervals**:

| Metric | Mean | P90 | P95 |
|---|---:|---:|---:|
| Weekly scheduled agent-hours | 874 | 1,238 | 1,372 |
| April scheduled agent-hours | 3,729 | 5,248 | 5,805 |
| April workload coverage (intervals) | 59.31% | 88.97% | 95.10% |
| April shortfall intervals | 166 | 45 | 20 |
| Estimated April workload shortfall (agent-hours) | 239.96 | 40.18 | 24.40 |

![Demand protection versus staffing trade-off](Figures/staffing_policy_tradeoff.png)

*Retrospective modeled comparison. Workload coverage means the fraction of evaluated hourly intervals where estimated workload did not exceed effective scheduled capacity; it is not a customer service-level guarantee.*

Moving from Mean to P90 reduced estimated shortfall by **83.26%**, while requiring **40.73%** more April scheduled agent-hours. Moving from P90 to P95 required another **10.61%** scheduled agent-hours to reduce the remaining estimated shortfall by **39.27%**. This illustrates **diminishing marginal returns** from choosing higher planning percentiles.

## 9. From Capacity Planning to Economic Decision Analysis

The model alone does not tell us which of these policies a bank *should* adopt. That depends partly on how the business values the consequences of insufficient capacity relative to scheduled staffing expenditure.

Because actual financial data were unavailable, I considered a **hypothetical normalized economic model**:

$$
C(p) = H_{\mathrm{scheduled}} + p \cdot H_{\mathrm{shortfall}},
$$

where one scheduled agent-hour costs **1 normalized unit** and $p$ is an assumed penalty per modeled workload-hour of shortfall. The inputs use April schedule and workload estimates; no observed abandonment costs, customer losses, or actual wage expenditures were available.

For the modeled April results, the break-even penalty thresholds were:

| Assumed penalty per workload-hour shortfall | Lowest-cost policy in this retrospective comparison |
|---|---|
| Below **7.60** | Mean |
| Between **7.60** and **35.30** | P90 |
| Above **35.30** | P95 |

![Illustrative economic policy thresholds](Figures/economic_policy_thresholds.png)

These thresholds are **conditional break-even calculations**, not calibrated economic recommendations. A different workload evaluation period, wage structure, service objective, or shortfall penalty could change them.

## 10. Sensitivity to Occupancy and Shrinkage

The baseline capacity calculation uses **80% occupancy** and **30% shrinkage** (56% effective capacity per scheduled agent-hour). I also evaluated three occupancy assumptions (75%, 80%, 85%) crossed with three shrinkage assumptions (25%, 30%, 35%). This produces **nine operating assumption combinations** and **27 optimization runs** across the Mean, P90, and P95 policies.

The reported analysis found that the preferred policy was unchanged relative to the baseline in **26 of 27 tested policy comparisons** at the evaluated penalty settings. The P90-to-P95 normalized switching threshold nevertheless varied from approximately **26.57 to 40.32**.

My main takeaway was that changes in effective agent capacity mostly alter the **number of scheduled hours needed to implement a chosen coverage policy**. They do not necessarily change which demand percentile is economically preferred for a given penalty assumption. The direction and extent of any change depend on the discrete shift model and the tested scenarios.

## 11. Lessons and Decision-Making Limitations

The most important learning was that a mathematically optimal answer is not necessarily an **operationally acceptable** one. For example, an assumed low shortfall penalty can make Mean-based staffing the cheapest choice in the economic model, even though it experienced workload shortfalls in roughly 41% of April's modeled operating-hour intervals.

An actual decision process might therefore require a minimum coverage or service performance constraint, rather than treating every outcome as exchangeable through a cost penalty.

Other limitations matter just as much:

- The dataset describes a historical Israeli bank's call center in 1999; these are **illustrative decisions**, not recommendations for its actual management.
- Demand percentiles, workload coverage, and scheduled staffing coverage do **not** establish customer waiting-time targets, abandonment rates, or queueing service levels.
- Workloads depend on imputed service durations, and April was used in downstream analysis; it is **not an untouched final holdout** for every result.
- Occupancy, shrinkage, shift types, and the shortfall penalty are modeling assumptions, not observed operating or financial parameters.
- Shift assignments are aggregate counts, not employee-by-employee rosters. Detailed feasibility would need contract rules, rest periods, skills, availability, and other constraints.
- Optimizing each demand-policy scenario separately is **deterministic integer programming**, not joint stochastic optimization of demand uncertainty.
- All improvements are **modeled relative comparisons**. No actual staffing reductions, economic savings, or customer service outcomes have been verified.

**Possible extensions:** impose minimum operating performance requirements; incorporate a queueing or simulation model; add detailed individual rostering; or jointly optimize uncertainty through suitable stochastic/robust formulations. These are future options, not completed project components.

## 12. Methods, Code, and Reproducibility

**Tools used across the project:** Python, pandas, NumPy, SciPy, Gurobi (`gurobipy`), Matplotlib, Seaborn, and Jupyter Notebooks.

**Methods:** data validation and demand definition; empirical and parametric quantile estimation; temporal model evaluation; service-duration and workload modeling; workload-based staffing capacity; shift coverage ILP; economic break-even analysis; and sensitivity analysis.

The project began with independently developed mathematical formulations and Python implementations, with guidance and debugging support. AI assistance was later used to consolidate reusable optimization functions, automate scenario evaluation, and produce selected figures. I do not represent all of the resulting code as written independently without assistance.

### Data access

- **Data provider:** Technion SEE Lab, [Anonymous Bank Call Centre Dataset](https://seelab.net.technion.ac.il/data/).
- **Monthly files:** [University of Bern dataset collection](https://www.math-stat.unibe.ch/studium/skripten_und_lehrmaterial/datensaetze_imsv/callcenter/index_ger.html).
- The original monthly records, customer/agent identifiers, and local processed datasets are **not redistributed in this repository**.
- The SEE Lab requests **acknowledgment and notification** when its data are used in published work; contact details appear on its [data repository page](https://seelab.net.technion.ac.il/data/).

### Reproducing the analysis

The Phase 1 notebooks document cleaning, demand estimation, service-duration analysis, and workload estimates. Users should obtain the data directly from the source and install the dependencies listed in `requirements.txt`.

**Current publication boundary:** The supplied project ZIP does not contain the Week 2 Gurobi model files or notebooks. These need to be committed and checked before the complete optimization results can be reproduced from this repository. The Week 2 numeric results here were transcribed from the author's December 12, 2026 progress report and have been arithmetically cross-checked, but their computation has **not yet been independently audited against the optimization source code**.
