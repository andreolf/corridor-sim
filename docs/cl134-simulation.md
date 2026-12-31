# Calle 134 simulation: exploratory results

Produced by `src/model/uxsim_cl134.py`; the model and its assumptions are
described at the top of that file. Exploratory: the free-flow rule was
chosen after the 2019 car-free-day speeds on this corridor had been seen,
and the two-pattern curve after the March 2019 scores of the first version.

Scores are for 06:00 to 20:00, all twelve segments, hourly speeds.
"Curve alone" is the volume-delay curve without the simulator; the
simulator takes its link speeds from that curve, so the two differ only
by vehicles that are on a link when the hour changes.

## Trained on February 2019, free-flow speed from the fastest daytime hour

Mean gap between simulation and curve, 06:00 to 20:00: 0.52 km/h.

| Days | Days (n) | Prediction | MAE km/h | MAPE % | Median predicted | Median measured |
|---|---|---|---|---|---|---|
| Normal weekdays, Febrero 2019 (training) | 19 | Naive profile | 2.17 | 12.6 | 19.1 | 19.3 |
| Normal weekdays, Febrero 2019 (training) | 19 | Curve alone, demand unchanged | 2.57 | 15.1 | 20.1 | 19.3 |
| Normal weekdays, Febrero 2019 (training) | 19 | Simulation, demand unchanged | 2.65 | 15.1 | 19.6 | 19.3 |
| Normal weekdays, Marzo 2019 (held out) | 20 | Naive profile | 2.41 | 14.0 | 19.1 | 18.9 |
| Normal weekdays, Marzo 2019 (held out) | 20 | Curve alone, demand unchanged | 2.68 | 15.8 | 19.9 | 18.9 |
| Normal weekdays, Marzo 2019 (held out) | 20 | Simulation, demand unchanged | 2.73 | 15.8 | 19.1 | 18.9 |
| Car-free day 2019-02-07 | 1 | Naive profile | 7.53 | 26.1 | 19.0 | 27.2 |
| Car-free day 2019-02-07 | 1 | Curve alone, demand unchanged | 7.44 | 25.8 | 19.7 | 27.2 |
| Car-free day 2019-02-07 | 1 | Simulation, demand unchanged | 7.89 | 27.5 | 19.0 | 27.2 |
| Car-free day 2019-02-07 | 1 | Curve alone, demand x 0.74 | 4.31 | 15.4 | 23.8 | 27.2 |
| Car-free day 2019-02-07 | 1 | Simulation, demand x 0.74 | 4.58 | 16.0 | 23.4 | 27.2 |

Number of demand patterns per direction, checked by leaving days out inside February 2019 (four folds):

| Patterns | Fitted values | Curve MAE km/h | Naive MAE km/h |
|---|---|---|---|
| 1 | 60 | 3.41 | 2.39 |
| 2 | 120 | 2.69 | 2.39 |
| 3 | 180 | 2.47 | 2.39 |

## Trained on February 2020, free-flow speed from the fastest daytime hour

Mean gap between simulation and curve, 06:00 to 20:00: 0.57 km/h.

| Days | Days (n) | Prediction | MAE km/h | MAPE % | Median predicted | Median measured |
|---|---|---|---|---|---|---|
| Normal weekdays, Febrero 2020 (training) | 19 | Naive profile | 2.47 | 15.7 | 17.9 | 18.0 |
| Normal weekdays, Febrero 2020 (training) | 19 | Curve alone, demand unchanged | 2.79 | 17.5 | 18.9 | 18.0 |
| Normal weekdays, Febrero 2020 (training) | 19 | Simulation, demand unchanged | 2.85 | 17.4 | 18.2 | 18.0 |
| Car-free day 2020-02-06 | 1 | Naive profile | 5.02 | 22.4 | 18.0 | 21.4 |
| Car-free day 2020-02-06 | 1 | Curve alone, demand unchanged | 4.87 | 21.7 | 18.9 | 21.4 |
| Car-free day 2020-02-06 | 1 | Simulation, demand unchanged | 5.08 | 22.2 | 18.3 | 21.4 |
| Car-free day 2020-02-06 | 1 | Curve alone, demand x 0.74 | 5.15 | 31.5 | 24.0 | 21.4 |
| Car-free day 2020-02-06 | 1 | Simulation, demand x 0.74 | 5.02 | 30.0 | 23.5 | 21.4 |

Number of demand patterns per direction, checked by leaving days out inside February 2020 (four folds):

| Patterns | Fitted values | Curve MAE km/h | Naive MAE km/h |
|---|---|---|---|
| 1 | 60 | 3.48 | 2.64 |
| 2 | 120 | 2.89 | 2.64 |
| 3 | 180 | 2.75 | 2.64 |

## Trained on February 2019, free-flow speed from night speeds (00:00-05:00)

Mean gap between simulation and curve, 06:00 to 20:00: 0.58 km/h.

| Days | Days (n) | Prediction | MAE km/h | MAPE % | Median predicted | Median measured |
|---|---|---|---|---|---|---|
| Normal weekdays, Febrero 2019 (training) | 19 | Naive profile | 2.17 | 12.6 | 19.1 | 19.3 |
| Normal weekdays, Febrero 2019 (training) | 19 | Curve alone, demand unchanged | 2.67 | 15.7 | 19.8 | 19.3 |
| Normal weekdays, Febrero 2019 (training) | 19 | Simulation, demand unchanged | 2.77 | 15.8 | 19.5 | 19.3 |
| Normal weekdays, Marzo 2019 (held out) | 20 | Naive profile | 2.41 | 14.0 | 19.1 | 18.9 |
| Normal weekdays, Marzo 2019 (held out) | 20 | Curve alone, demand unchanged | 2.76 | 16.3 | 19.8 | 18.9 |
| Normal weekdays, Marzo 2019 (held out) | 20 | Simulation, demand unchanged | 2.85 | 16.4 | 19.4 | 18.9 |
| Car-free day 2019-02-07 | 1 | Naive profile | 7.53 | 26.1 | 19.0 | 27.2 |
| Car-free day 2019-02-07 | 1 | Curve alone, demand unchanged | 7.53 | 26.3 | 19.7 | 27.2 |
| Car-free day 2019-02-07 | 1 | Simulation, demand unchanged | 8.01 | 28.2 | 19.3 | 27.2 |
| Car-free day 2019-02-07 | 1 | Curve alone, demand x 0.74 | 5.17 | 22.5 | 29.8 | 27.2 |
| Car-free day 2019-02-07 | 1 | Simulation, demand x 0.74 | 4.58 | 19.5 | 28.6 | 27.2 |
