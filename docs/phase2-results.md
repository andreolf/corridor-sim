# Phase 2: city-wide model results

Produced by `src/model/citywide.py` under `phase2-plan.md`, which was written
before the test months were downloaded. Exploratory; nothing is calibrated.

**Phase 2 result: Pass.** A day passes when the model's error is 0.80 times the naive profile's or less; both deciding days must pass.

## By day, all segments, 06:00-20:00

| Day | What | Decides | Segments | Naive MAE km/h | Model MAE km/h | Ratio | Result | Median predicted | Median measured |
|---|---|---|---|---|---|---|---|---|---|
| 2020-03-20 | Stay-at-home drill | yes | 646 | 10.51 | 6.50 | 0.62 | Pass | 27.0 | 32.4 |
| 2022-09-22 | Car-free day | yes | 638 | 5.24 | 3.80 | 0.73 | Pass | 22.1 | 23.1 |
| 2019-02-07 | Car-free day | no | 639 | 4.76 | 3.97 | 0.83 | Fail | 24.5 | 23.6 |
| 2020-02-06 | Car-free day | no | 654 | 3.65 | 4.35 | 1.19 | Fail | 23.6 | 20.9 |

## Share of corridors where the model beats the naive profile

Corridors with at least 4 segments.

| Day | Corridors | Model better | Model at or below 0.80 x naive |
|---|---|---|---|
| 2019-02-07 | 45 | 33 | 26 |
| 2020-02-06 | 48 | 10 | 1 |
| 2020-03-20 | 46 | 45 | 41 |
| 2022-09-22 | 44 | 41 | 33 |

## Every prediction

| Day | Scope | Prediction | MAE km/h | MAPE % | Ratio to naive | Median predicted | Median measured | Segment-hours |
|---|---|---|---|---|---|---|---|---|
| 2020-03-20 | All segments | Naive profile | 10.51 | 31.2 | 1.00 | 21.3 | 32.4 | 8,915 |
| 2020-03-20 | All segments | Model, demand x 0.15 | 6.50 | 20.3 | 0.62 | 27.0 | 32.4 | 8,915 |
| 2020-03-20 | Without Calle 134 | Model, demand x 0.15 | 6.48 | 20.3 | 0.62 | 27.0 | 32.4 | 8,747 |
| 2020-03-20 | All segments | Model, demand x 0.15, free-flow x 1.2 | 5.81 | 20.1 | 0.55 | 32.4 | 32.4 | 8,915 |
| 2022-09-22 | All segments | Naive profile | 5.24 | 21.6 | 1.00 | 19.1 | 23.1 | 8,834 |
| 2022-09-22 | All segments | Model, demand x 0.74 | 3.80 | 16.7 | 0.73 | 22.1 | 23.1 | 8,834 |
| 2022-09-22 | Without Calle 134 | Model, demand x 0.74 | 3.78 | 16.7 | 0.73 | 22.1 | 23.0 | 8,666 |
| 2022-09-22 | All segments | Model, demand x 0.55 | 3.70 | 17.2 | 0.71 | 23.6 | 23.1 | 8,834 |
| 2022-09-22 | All segments | Model, demand x 0.74, free-flow x 1.2 | 4.50 | 20.7 | 0.86 | 24.8 | 23.1 | 8,834 |
| 2019-02-07 | All segments | Naive profile | 4.76 | 19.8 | 1.00 | 20.9 | 23.6 | 8,046 |
| 2019-02-07 | All segments | Model, demand x 0.74 | 3.97 | 19.1 | 0.83 | 24.5 | 23.6 | 8,046 |
| 2019-02-07 | Without Calle 134 | Model, demand x 0.74 | 3.97 | 19.2 | 0.84 | 24.5 | 23.5 | 7,892 |
| 2019-02-07 | All segments | Model, demand x 0.74, free-flow x 1.2 | 5.43 | 26.3 | 1.14 | 27.2 | 23.6 | 8,046 |
| 2020-02-06 | All segments | Naive profile | 3.65 | 18.3 | 1.00 | 20.3 | 20.9 | 8,445 |
| 2020-02-06 | All segments | Model, demand x 0.74 | 4.35 | 25.2 | 1.19 | 23.6 | 20.9 | 8,445 |
| 2020-02-06 | Without Calle 134 | Model, demand x 0.74 | 4.34 | 25.1 | 1.20 | 23.6 | 20.9 | 8,277 |
| 2020-02-06 | All segments | Model, demand x 0.74, free-flow x 1.2 | 6.28 | 35.1 | 1.72 | 26.3 | 20.9 | 8,445 |

## Normal days (context only)

On normal days the model is the naive profile. The February 2019 profile scored against 20 normal weekdays of March 2019: MAE 2.25 km/h, MAPE 11.9%, 644 segments.
