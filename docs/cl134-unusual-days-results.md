# Calle 134: unusual-day results

Produced by `src/model/cl134_unusual.py` under the plan in
`cl134-unusual-days-plan.md`, which was written before these months were
downloaded. Nothing was fitted to a test day. Exploratory.

**Overall: 3 of 4 pass: the model responds to demand changes on this street.** A day passes when the simulation's error is 0.80 times the naive profile's or less.

## Deciding days

| Day | What | Naive MAE km/h | Simulation MAE km/h | Ratio | Result |
|---|---|---|---|---|---|
| 2019-02-07 | Car-free day (scored earlier) | 7.53 | 4.58 | 0.61 | Pass |
| 2020-02-06 | Car-free day (scored earlier) | 5.02 | 5.02 | 1.00 | Fail |
| 2020-03-20 | Stay-at-home drill | 14.80 | 8.32 | 0.56 | Pass |
| 2022-09-22 | Car-free day | 7.68 | 5.17 | 0.67 | Pass |

## Reported alongside (not deciding)

| Day | What | Naive MAE km/h | Simulation MAE km/h | Ratio |
|---|---|---|---|---|
| 2020-03-24 | National quarantine | 12.90 | 6.37 | 0.49 |
| 2020-03-25 | National quarantine | 12.45 | 6.38 | 0.51 |
| 2020-03-27 | National quarantine | 12.88 | 6.81 | 0.53 |
| 2020-03-30 | National quarantine | 13.86 | 7.29 | 0.53 |
| 2020-03-31 | National quarantine | 13.87 | 7.42 | 0.53 |

## Every prediction, 06:00-20:00

| Day | Prediction | MAE km/h | MAPE % | Median predicted | Median measured | Segment-hours |
|---|---|---|---|---|---|---|
| 2020-03-20 | Naive profile | 14.80 | 41.0 | 19.3 | 34.4 | 168 |
| 2020-03-20 | Curve alone, demand unchanged | 14.72 | 40.7 | 19.0 | 34.4 | 168 |
| 2020-03-20 | Simulation, demand unchanged | 15.22 | 42.3 | 18.5 | 34.4 | 168 |
| 2020-03-20 | Curve alone, demand x 0.15 | 7.73 | 21.3 | 28.2 | 34.4 | 168 |
| 2020-03-20 | Simulation, demand x 0.15 (decides) | 8.32 | 22.8 | 27.7 | 34.4 | 168 |
| 2020-03-20 | Curve alone, night free-flow, demand x 0.15 | 6.47 | 23.3 | 40.9 | 34.4 | 168 |
| 2022-09-22 | Naive profile | 7.68 | 27.5 | 19.8 | 28.8 | 168 |
| 2022-09-22 | Curve alone, demand unchanged | 7.33 | 26.0 | 19.4 | 28.8 | 168 |
| 2022-09-22 | Simulation, demand unchanged | 7.73 | 27.5 | 19.0 | 28.8 | 168 |
| 2022-09-22 | Curve alone, demand x 0.74 | 4.86 | 18.4 | 24.4 | 28.8 | 168 |
| 2022-09-22 | Simulation, demand x 0.74 (decides) | 5.17 | 19.5 | 23.7 | 28.8 | 168 |
| 2022-09-22 | Curve alone, night free-flow, demand x 0.74 | 3.98 | 17.9 | 28.6 | 28.8 | 168 |
| 2022-09-22 | Curve alone, demand x 0.55 | 3.99 | 16.7 | 25.6 | 28.8 | 168 |
| 2022-09-22 | Simulation, demand x 0.55 | 4.23 | 17.4 | 25.2 | 28.8 | 168 |
| 2020-03-24 | Naive profile | 12.90 | 37.9 | 19.3 | 33.2 | 168 |
| 2020-03-24 | Curve alone, demand unchanged | 12.83 | 37.6 | 19.0 | 33.2 | 168 |
| 2020-03-24 | Simulation, demand unchanged | 13.31 | 39.2 | 18.5 | 33.2 | 168 |
| 2020-03-24 | Curve alone, demand x 0.15 | 5.87 | 16.7 | 28.2 | 33.2 | 168 |
| 2020-03-24 | Simulation, demand x 0.15 | 6.37 | 18.1 | 27.7 | 33.2 | 168 |
| 2020-03-24 | Curve alone, night free-flow, demand x 0.15 | 7.75 | 28.7 | 40.9 | 33.2 | 168 |
| 2020-03-25 | Naive profile | 12.45 | 36.8 | 19.3 | 33.2 | 168 |
| 2020-03-25 | Curve alone, demand unchanged | 12.36 | 36.4 | 19.0 | 33.2 | 168 |
| 2020-03-25 | Simulation, demand unchanged | 12.88 | 38.1 | 18.5 | 33.2 | 168 |
| 2020-03-25 | Curve alone, demand x 0.15 | 5.99 | 17.4 | 28.2 | 33.2 | 168 |
| 2020-03-25 | Simulation, demand x 0.15 | 6.38 | 18.3 | 27.7 | 33.2 | 168 |
| 2020-03-25 | Curve alone, night free-flow, demand x 0.15 | 8.02 | 30.7 | 40.9 | 33.2 | 168 |
| 2020-03-27 | Naive profile | 12.88 | 37.6 | 19.1 | 34.0 | 156 |
| 2020-03-27 | Curve alone, demand unchanged | 12.76 | 37.1 | 18.9 | 34.0 | 156 |
| 2020-03-27 | Simulation, demand unchanged | 13.27 | 38.8 | 18.5 | 34.0 | 156 |
| 2020-03-27 | Curve alone, demand x 0.15 | 6.38 | 18.5 | 28.2 | 34.0 | 156 |
| 2020-03-27 | Simulation, demand x 0.15 | 6.81 | 19.5 | 27.7 | 34.0 | 156 |
| 2020-03-27 | Curve alone, night free-flow, demand x 0.15 | 7.73 | 29.3 | 40.9 | 34.0 | 156 |
| 2020-03-30 | Naive profile | 13.86 | 39.4 | 19.3 | 34.9 | 168 |
| 2020-03-30 | Curve alone, demand unchanged | 13.78 | 39.1 | 19.0 | 34.9 | 168 |
| 2020-03-30 | Simulation, demand unchanged | 14.30 | 40.7 | 18.5 | 34.9 | 168 |
| 2020-03-30 | Curve alone, demand x 0.15 | 6.70 | 18.4 | 28.2 | 34.9 | 168 |
| 2020-03-30 | Simulation, demand x 0.15 | 7.29 | 20.0 | 27.7 | 34.9 | 168 |
| 2020-03-30 | Curve alone, night free-flow, demand x 0.15 | 6.87 | 25.6 | 40.9 | 34.9 | 168 |
| 2020-03-31 | Naive profile | 13.87 | 39.7 | 19.3 | 34.8 | 168 |
| 2020-03-31 | Curve alone, demand unchanged | 13.80 | 39.4 | 19.0 | 34.8 | 168 |
| 2020-03-31 | Simulation, demand unchanged | 14.31 | 41.0 | 18.5 | 34.8 | 168 |
| 2020-03-31 | Curve alone, demand x 0.15 | 6.84 | 19.1 | 28.2 | 34.8 | 168 |
| 2020-03-31 | Simulation, demand x 0.15 | 7.42 | 20.6 | 27.7 | 34.8 | 168 |
| 2020-03-31 | Curve alone, night free-flow, demand x 0.15 | 7.06 | 25.6 | 40.9 | 34.8 | 168 |

## Missing data

- 2020-03-26: missing data (10 training days, 72 daytime segment-hours)
