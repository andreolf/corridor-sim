# Metro Line 1: what-if scenario

Frozen 2027-01-01. Produced by `src/model/metro_scenario.py`; the numbers are in
`scenario/metro_line1_scenario.csv`. **This is a what-if scenario, not a
forecast.** It says what the model gives for an assumed change in demand.
It does not say what the metro will do.

## Summary

- With 10% of car and motorbike trips removed, the model gives +0.3 km/h over the day on a base of 17.6 km/h; with 20%, +0.5 km/h. By this model, on these assumptions, the effect on road speeds is small.
- The evidence for the model on these particular roads is weak. On the three car-free days its error was 0.81, 0.91, 1.23 times the naive profile's, against a pass mark of 0.80. It passed only on the stay-at-home drill, a far larger change than any of the levels here.
- Only 33 of the 48 segments have September 2022 speeds; the rest are left out, not filled in.

## What is assumed

- **Where.** 48 sensor segments on the roads Line 1 follows: Av. Villavicencio (Av. Primero de Mayo to Calle 57B Sur) (4); Av. Primero de Mayo (Av. Villavicencio to NQS) (12); Calle 1 (Carrera 25 to Av. Caracas) (4); Av. Caracas (Calle 1 to Calle 72) (28).
- **How much.** No public figure was found for the share of car and motorbike
  trips the metro removes from these roads. The Conpes 3900 evaluation gives
  city-wide totals only (547 million fewer bus and car kilometres), and the
  2017 demand study's modal-shift tables could not be opened. Three levels are
  shown instead: 5%, 10% and 20% of car and motorbike trips. These are
  assumptions.
- **Share to traffic.** On a car-free day sensors counted 0.74 of normal
  traffic. Removing a share s of car and motorbike trips is taken as a
  multiplier of 1 - s x 0.26: 5% gives 0.987, 10% gives 0.974, 20% gives 0.948.
- **Base.** Weekday speeds of September 2022 (21 days), the latest month
  downloaded. Public speed data ends in November 2022.

## What the model gives

Mean speed over the metro segments, km/h.

| Hours | Base | 5% fewer trips | 10% fewer | 20% fewer |
|---|---|---|---|---|
| Morning peak, 06:00-09:00 | 18.4 | 18.5 (+0.1) | 18.6 (+0.2) | 18.8 (+0.4) |
| Midday, 11:00-14:00 | 17.9 | 18.0 (+0.1) | 18.2 (+0.2) | 18.4 (+0.5) |
| Evening peak, 16:00-19:00 | 15.9 | 16.1 (+0.2) | 16.3 (+0.4) | 16.6 (+0.7) |
| All day, 06:00-20:00 | 17.6 | 17.7 (+0.1) | 17.8 (+0.3) | 18.1 (+0.5) |

By road, all day:

| Road | Segments | Base | 10% fewer trips | 20% fewer |
|---|---|---|---|---|
| Av. Caracas (Calle 1 to Calle 72) | 24 | 17.6 | 17.8 (+0.2) | 18.1 (+0.5) |
| Calle 1 (Carrera 25 to Av. Caracas) | 4 | 17.1 | 17.4 (+0.3) | 17.6 (+0.5) |
| Av. Primero de Mayo (Av. Villavicencio to NQS) | 5 | 17.9 | 18.3 (+0.4) | 18.6 (+0.7) |

## Does the model work on these roads?

The same segments on the days when car traffic really was cut. A ratio at
or below 0.80 is the pass mark used everywhere else.

| Day | What | Demand | Segments | Normal profile | Measured | Model | Model error / naive error |
|---|---|---|---|---|---|---|---|
| 2020-03-20 | Stay-at-home drill | x 0.15 | 44 | 20.6 | 29.7 | 25.1 | 0.65 |
| 2022-09-22 | Car-free day | x 0.74 | 33 | 17.6 | 19.2 | 19.7 | 0.81 |
| 2019-02-07 | Car-free day | x 0.74 | 44 | 20.9 | 23.1 | 23.7 | 0.91 |
| 2020-02-06 | Car-free day | x 0.74 | 44 | 19.9 | 20.5 | 22.4 | 1.23 |

## What is not in the scenario

- The TransMilenio busway on Av. Caracas, and whatever happens to it and to
  road space once the metro runs.
- New trips that appear when a road gets faster.
- Traffic moving to or from parallel roads.
- Motorbikes, which are a growing share of traffic and are handled as cars.
- Anything that changes between 2022 and the opening, including the works.
