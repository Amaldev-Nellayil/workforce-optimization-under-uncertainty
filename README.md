# Workforce Optimization Under Demand Uncertainty

### A Banking Call Centre Case Study

**Project Status:** Phase 1 - Demand, Workload & Workforce Capacity Estimation (Completed)

**Next Phase:** Mathematical Optimization & Workforce Scheduling

## 1. The Business Problem

Imagine being asked the following question by a bank's operations manager:

*How many customer service agents should we schedule throughout the week to meet customer demand without unnecessarily increasing staffing costs?*

At first, this might seem like a straightforward calculation. Examine historical call volumes, estimate how many calls an agent can handle, and determine the number of agents required.

However, there's an important complication: **customer demand is uncertain.**

Call volumes fluctuate throughout the day, between weekdays, and even between otherwise similar periods. Scheduling based only on average demand could leave the bank short of capacity during busy periods, potentially increasing waiting times and customer abandonment. On the other hand, planning for unusually high demand at every hour could result in significant excess capacity.

The challenge is therefore not simply predicting how many calls will arrive. It is understanding how uncertainty affects staffing decisions and the trade-offs involved.

This project approaches that problem using historical operational data, statistical analysis, probabilistic demand estimation, and eventually mathematical optimization.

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

## 7. What This Project Has Taught Me

Beyond the statistical techniques and Python implementation, this project has reinforced several important aspects of analytical problem-solving.

**Defining the problem comes before selecting the model.** An incorrect definition of customer demand would undermine even a sophisticated statistical model.

**Data preparation requires judgment.** Every unusual observation does not need to be removed or corrected, especially when doing so could distort the business process being studied.

**Models should be evaluated on their usefulness for decisions.** Predictive coverage, forecast errors, and cost implications answer different questions. A model's statistical performance must be interpreted in the context of its intended use.

**Uncertainty creates trade-offs, not automatic answers.** The P90 and P95 scenarios demonstrate why a higher demand estimate isn't necessarily the optimal staffing policy.

The process has also helped me develop greater familiarity with independent Python analysis, reusable data-processing functions, statistical modeling, model validation, and quantitative business reasoning.

## 8. Assumptions and Limitations

Several limitations are important when interpreting these findings:

- The dataset represents an Israeli bank's historical operations in 1999.
- Hourly demand coverage does not establish customer service levels, waiting times, or abandonment probabilities.
- Workload-based staffing calculations do not capture all queueing dynamics.
- The April reference workload includes imputed service durations and is not completely independent of the service-duration estimation methodology.
- The assumed occupancy and shrinkage values were not measured from the historical bank.
- April was used in subsequent model comparisons, so it should not be described as an untouched final holdout for every modeling decision.
- Historical staffing costs, actual shift schedules, and realized financial benefits are unavailable.

## 9. Technical Tools

**Python:** pandas, NumPy, SciPy, Matplotlib, Seaborn

**Development:** Jupyter Notebooks, VS Code

**Data processing:** Reusable Python functions, datetime transformations, Parquet files

**Analytical methods:** Exploratory analysis, probability distributions, percentile estimation, model evaluation, workload modeling, and capacity estimation

The project includes independently developed analytical work alongside AI-assisted debugging, visualization, and selected implementation components.

## 10. What's Next - Mathematical Optimization

Phase 1 has established a foundation for estimating uncertain hourly demand, service workload, and preliminary workforce requirements.

**Phase 2 will focus on turning those requirements into practical staffing decisions.**

Planned work includes:

- Defining feasible employee shift patterns.
- Modeling workforce coverage requirements.
- Introducing staffing costs and insufficient-capacity penalties.
- Formulating an integer optimization problem.
- Implementing and evaluating the model using Gurobi.
- Examining how different planning assumptions affect optimized scheduling decisions.

The ultimate goal is to move from understanding uncertainty to determining defensible workforce schedules under business constraints.

**Current status:** Demand, workload, and workforce capacity estimation completed. Mathematical optimization and shift scheduling remain in development.

---

### Data Acknowledgment

This independent educational project uses the Anonymous Bank Call Centre Dataset provided by the Technion SEE Lab. Original call-level datasets and identifying records are not redistributed in this repository.

Dataset: https://seelab.net.technion.ac.il/data/
