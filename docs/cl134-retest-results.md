# Calle 134: clean re-test results

Produced by `src/model/cl134_retest.py` under the plan in
`cl134-retest-plan.md`, which was written before these months were
downloaded. Model and naive profile are both from February 2019; nothing
was refitted. Exploratory: this is a normal-day test only.

Test days: 134 normal weekdays, 2019-04-01 to 2019-10-31, 137,546 15-minute rows on twelve segments.

**Result: Marginal.** Simulation 3.09 km/h against 2.80 for the naive profile, a ratio of 1.102 (pass is 1.10 or less, marginal 1.25 or less). The naive profile itself exceeds 3.0 km/h or 12% on these days, so by the plan this is reported as drift and the ratio alone decided.

## Pooled over all test days

| Hours | Prediction | MAE km/h | MAPE % | Median predicted | Median measured | Segment-hours |
|---|---|---|---|---|---|---|
| 06:00-20:00 (decides) | Naive profile | 2.80 | 16.0 | 19.0 | 18.9 | 20,422 |
| 06:00-20:00 (decides) | Curve alone | 3.02 | 17.5 | 19.9 | 18.9 | 20,422 |
| 06:00-20:00 (decides) | Simulation | 3.09 | 17.4 | 19.1 | 18.9 | 20,422 |
| 00:00-24:00 | Naive profile | 3.38 | 14.3 | 24.2 | 24.2 | 35,304 |
| 00:00-24:00 | Curve alone | 5.88 | 20.4 | 22.6 | 24.2 | 35,304 |
| 00:00-24:00 | Simulation | 6.18 | 21.0 | 22.3 | 24.2 | 35,304 |

## By month, 06:00-20:00

| Month | Days | Naive MAE | Curve MAE | Simulation MAE | Simulation / naive |
|---|---|---|---|---|---|
| 2019-04 | 18 | 2.40 | 2.69 | 2.66 | 1.11 |
| 2019-05 | 22 | 2.65 | 2.86 | 2.88 | 1.09 |
| 2019-06 | 9 | 2.93 | 3.19 | 3.18 | 1.08 |
| 2019-07 | 22 | 3.12 | 3.31 | 3.51 | 1.13 |
| 2019-08 | 20 | 2.67 | 2.86 | 2.96 | 1.11 |
| 2019-09 | 21 | 2.73 | 2.95 | 3.02 | 1.10 |
| 2019-10 | 22 | 2.99 | 3.21 | 3.25 | 1.09 |
