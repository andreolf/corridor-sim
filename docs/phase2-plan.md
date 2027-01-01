# Phase 2: city-wide model, test plan

Written 2027-01-01, before the city-wide speeds for March 2019, March 2020
and September 2022 were downloaded or looked at. Do not change this file
after the scores are seen; if it must change, record why under Amendments.

## Question

Does a speed-response model, applied to every sensor segment in the city,
predict measured speeds on documented unusual days better than the naive
profile does?

## Model (fixed here)

For each sensor segment and each hour 06:00 to 19:00:

- `profile(h)`: median over the training days of the hourly mean speed. This
  is the naive profile.
- `free`: the fastest hour of that profile (the rule frozen for Calle 134).
- Demand index: `x(h) = (free / profile(h) - 1) ^ (1/4)`, the volume-delay
  curve `speed = free / (1 + x^4)` solved for `x`.
- Prediction when demand is multiplied by `m`:
  `speed(h) = free / (1 + (m * x(h))^4)`.

Nothing is fitted beyond the profile. There are no tuned parameters: the
exponent 4 and the free-flow rule are carried over from Phase 1.

**On a normal day (`m = 1`) this model is the naive profile, exactly.** It
therefore cannot be better or worse than the naive profile on normal days,
and no normal-day pass is claimed. This differs from the Calle 134 model,
which compressed each direction into two demand patterns and was about 10%
worse than the profile; that compression is dropped. The naive profile's own
error on held-out normal weekdays (March 2019, trained on February 2019) is
reported for context only.

## Data

City-wide hourly mean speeds per segment from
`src/ingest/bitcarrier_citywide_hourly.py` (server-side aggregates, hours 06
to 19, segments only).

## Test days, multipliers and training days

Same days, demand figures and sources as `cl134-unusual-days-plan.md`.

| Day | What | Restricted hours in the data | Multiplier | Training days | Status |
|---|---|---|---|---|---|
| Fri 2020-03-20 | Stay-at-home drill | 06 to 19 | 0.15 | Weekdays 2 to 13 March 2020 | **Deciding** (not yet downloaded) |
| Thu 2022-09-22 | Car-free day | 06 to 19 | 0.74 | Other weekdays of September 2022 | **Deciding** (not yet downloaded) |
| Thu 2019-02-07 | Car-free day | 06 to 18 | 0.74 | Other weekdays of February 2019 | Reported, not deciding |
| Thu 2020-02-06 | Car-free day | 06 to 18 | 0.74 | Other weekdays of February 2020 | Reported, not deciding |

The two February days do not decide because their city-wide speeds were
already looked at in the car-free-day screen and on the results page.
Calle 134's twelve segments have also been scored on all four days; they are
included in the city-wide figure and a figure without them is reported too.
For 2022 the 0.55 variant is reported alongside.

A segment is scored on a day only if its training profile has at least 5
days in every hour used, and it has a measurement on the test day for that
hour.

## Pass marks

- **Per day:** pass if the model's mean absolute error over all scored
  segment-hours is at or below **0.80 ×** the naive profile's.
- **Phase 2 passes** only if both deciding days pass. One of two is
  "partly". None is "no".

Reported without deciding:

- The share of corridors (road names with at least four segments) on which
  the model beats the naive profile, per day.
- Median predicted against median measured speed, to show whether the model
  speeds up too little, as it did on Calle 134.
- A free-flow sensitivity: `free` set to 1.2 × the fastest profile hour.

## What a pass would and would not mean

A pass means the response to a large, documented, city-wide drop in demand
is useful across the sensor network. It would not mean the model is
calibrated for a metro: a metro moves some trips on some corridors, changes
bus services, and may change road space, none of which these days test.

## Amendments

None.
