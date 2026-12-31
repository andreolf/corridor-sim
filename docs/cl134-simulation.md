# Calle 134 simulation: exploratory results

Produced by `src/model/uxsim_cl134.py`; the model and its assumptions are
described at the top of that file. Exploratory: the free-flow rule was
chosen after the 2019 car-free-day speeds on this corridor had been seen.

Scores are for 06:00 to 20:00, all twelve segments, hourly speeds.

## Trained on February 2019, free-flow speed from the fastest daytime hour

kappa = 1.000; MAE against the training profile 5.52 km/h.

| Days | Days (n) | Prediction | MAE km/h | MAPE % | Median predicted | Median measured |
|---|---|---|---|---|---|---|
| Normal weekdays, Febrero 2019 (training) | 19 | Naive profile | 2.17 | 12.6 | 19.1 | 19.3 |
| Normal weekdays, Febrero 2019 (training) | 19 | Simulation, demand unchanged | 5.89 | 36.7 | 23.2 | 19.3 |
| Normal weekdays, Marzo 2019 (held out) | 20 | Naive profile | 2.41 | 14.0 | 19.1 | 18.9 |
| Normal weekdays, Marzo 2019 (held out) | 20 | Simulation, demand unchanged | 6.20 | 38.3 | 22.8 | 18.9 |
| Car-free day 2019-02-07 | 1 | Naive profile | 7.53 | 26.1 | 19.0 | 27.2 |
| Car-free day 2019-02-07 | 1 | Simulation, demand unchanged | 6.00 | 21.5 | 22.8 | 27.2 |
| Car-free day 2019-02-07 | 1 | Simulation, demand x 0.74 | 3.25 | 12.8 | 25.3 | 27.2 |

## Trained on February 2020, free-flow speed from the fastest daytime hour

kappa = 0.998; MAE against the training profile 5.68 km/h.

| Days | Days (n) | Prediction | MAE km/h | MAPE % | Median predicted | Median measured |
|---|---|---|---|---|---|---|
| Normal weekdays, Febrero 2020 (training) | 19 | Naive profile | 2.47 | 15.7 | 17.9 | 18.0 |
| Normal weekdays, Febrero 2020 (training) | 19 | Simulation, demand unchanged | 6.38 | 41.8 | 24.2 | 18.0 |
| Car-free day 2020-02-06 | 1 | Naive profile | 5.02 | 22.4 | 18.0 | 21.4 |
| Car-free day 2020-02-06 | 1 | Simulation, demand unchanged | 6.39 | 36.1 | 24.2 | 21.4 |
| Car-free day 2020-02-06 | 1 | Simulation, demand x 0.74 | 6.25 | 41.8 | 26.2 | 21.4 |

## Trained on February 2019, free-flow speed from night speeds (00:00-05:00)

kappa = 0.876; MAE against the training profile 8.71 km/h.

| Days | Days (n) | Prediction | MAE km/h | MAPE % | Median predicted | Median measured |
|---|---|---|---|---|---|---|
| Normal weekdays, Febrero 2019 (training) | 19 | Naive profile | 2.17 | 12.6 | 19.1 | 19.3 |
| Normal weekdays, Febrero 2019 (training) | 19 | Simulation, demand unchanged | 9.02 | 46.5 | 16.8 | 19.3 |
| Normal weekdays, Marzo 2019 (held out) | 20 | Naive profile | 2.41 | 14.0 | 19.1 | 18.9 |
| Normal weekdays, Marzo 2019 (held out) | 20 | Simulation, demand unchanged | 8.80 | 45.4 | 16.8 | 18.9 |
| Car-free day 2019-02-07 | 1 | Naive profile | 7.53 | 26.1 | 19.0 | 27.2 |
| Car-free day 2019-02-07 | 1 | Simulation, demand unchanged | 10.84 | 39.8 | 17.4 | 27.2 |
| Car-free day 2019-02-07 | 1 | Simulation, demand x 0.74 | 10.40 | 44.3 | 36.0 | 27.2 |
