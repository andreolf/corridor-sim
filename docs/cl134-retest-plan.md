# Calle 134: clean re-test plan

Written 2026-12-31, **before** any Calle 134 speeds from April to October
2019 were downloaded or looked at. Do not change after seeing the results;
if it must change, record why under Amendments.

## Why

The second version of the Calle 134 model (`src/model/uxsim_cl134.py`) scored
2.73 km/h on March 2019 against 2.41 for the naive profile. That is not a
clean test: the first version's March scores had been seen before the second
version was designed. This re-test uses months the model has never touched.

## What is frozen

- Code: `src/model/uxsim_cl134.py` as merged to `main` in commit `7e85b75`
  (repository head `d85a614`). Two demand patterns per direction, free-flow
  speed from the fastest daytime hour, exponent 4, all constants as
  committed.
- Training data: normal weekdays of February 2019 only, as before. Nothing
  is refitted on later months. The naive profile is also the February 2019
  profile.
- If the code has to change to read the new months (a data-format problem),
  the change is recorded under Amendments and must not touch the model.

## Test days

Weekdays from 1 April to 31 October 2019 on the twelve Calle 134 segments,
excluding the public holidays listed in `src/model/baseline.py` (18 and 19
April, 1 May, 3 and 24 June, 1 July, 7 and 19 August, 14 October).

Data rules, the same as for Av. Caracas, none of which fills a gap:

- rows are kept by their own timestamp, not by the file they came in (the
  "June 2019" file is known to be half June 2020, and July spills into
  August);
- only TYPE 1 rows with a positive speed; one row per segment and 15-minute
  bin;
- a segment-hour with no data on a day is simply not scored.

## What is scored

Hourly mean speed per segment and day, 06:00 to 20:00 (the model's free-flow
rule is a daytime rule, so daytime decides). Mean absolute error and mean
absolute percentage error, pooled over all segment-hours of all test days.

- **Deciding prediction:** "Simulation, demand unchanged".
- Reported alongside, not deciding: the curve alone; each month separately;
  the all-day (00:00 to 24:00) figures.

## Pass marks

The normal-day cut-offs of `validation-plan.md`, unchanged:

| Result | Condition |
|---|---|
| Pass | MAE ≤ 1.10 × naive MAE, and MAE ≤ 3.0 km/h, and MAPE ≤ 12% |
| Marginal | MAE ≤ 1.25 × naive MAE, and MAE ≤ 3.5 km/h, and MAPE ≤ 15% |
| Fail | anything else |

If the naive profile itself exceeds 3.0 km/h or 12% on these days, that is
reported as drift in the data and the ratio test alone decides.

## What this test cannot show

It is a normal-day test only. It says nothing about whether the model
responds correctly to a day that is not normal. A pass or marginal result
here would not make the model "calibrated": the car-free-day results stay as
reported in `cl134-simulation.md`.

## Amendments

None.
