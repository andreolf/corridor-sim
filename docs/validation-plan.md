# Validation plan — Av. Caracas, Calle 32–63

Written 2026-12-29, before any model is fitted. Status: **confirmed by the
project owner on 2026-12-29, before any fitting.** It does not change after
held-out results are seen. Any later change is recorded under
[Amendments](#amendments) with the reason.

Everything produced under this plan is **exploratory** until it passes.

## Decision this plan rests on

Demand is estimated from the 2019 speeds. No vehicle counts from 2019 exist
publicly for this stretch (see `data-audit.md`), and none from other years
are used to set demand.

Consequences, stated before fitting:

- **Demand is a ratio, not a number of vehicles.** Speeds alone identify how
  loaded a segment is relative to its capacity. They cannot separate "more
  vehicles" from "less capacity". No output of Phase 1 is a vehicle count.
- **On normal days the model cannot beat the naive profile by much.** Its
  demand is fitted to the same speeds the naive profile summarises. Matching
  the naive profile with far fewer numbers is the most it can show there.
- **The only real test is the perturbed day,** and only if the change in
  demand on that day is fixed from outside the speed data (see below).

## Data and split

- Segments: the twelve in `src/model/baseline.py` (`STRETCH`).
- Days: normal weekdays as defined there (Monday to Friday, no public
  holiday, no perturbed day).
- **Training:** 1 February to 31 July 2019, 112 weekdays.
- **Held-out, normal:** 1 August to 31 October 2019, 63 weekdays. Split by
  time, not at random, so that drift counts against the model.
- **Held-out, perturbed:**
  - Car-free day, Thursday 7 February 2019.
  - Car-free day, Thursday 6 February 2020, if the February 2020 file passes
    the same checks as the 2019 files. It is scored against the same
    training-period fit; the normal weekdays of February 2020 are scored
    alongside it as a control for one year of drift.
- All fitting, including the naive profile used for scoring, uses training
  days only.

## What has already been seen

Honesty about leakage, since this plan is written after the baseline:

- The baseline figure and table use all 175 weekdays, including August to
  October. Only medians and quartiles per segment and time of day were
  looked at, not individual held-out days.
- One summary of the 2019 car-free day was computed during the audit: the
  daytime median speed over all Caracas segments was 20.6 km/h, against 19.2
  to 19.5 km/h on the other Thursdays that month.
- The noise figures below use training months only.

## Metrics

For each observed (segment, 15-minute bin, day) with a prediction:

- absolute error = |predicted − observed| in km/h
- percentage error = absolute error ÷ observed

MAE and MAPE are the means over observations. Bins with no observation are
skipped, never filled. Reported for every rung: overall, per segment, per
hour of day, and for daytime (06:00–20:00) separately.

## Reference noise level (training months only)

How well a profile built on some training months predicts other training
months:

| Fit on | Scored on | MAE all day | MAPE all day | MAE 06–20h | Daily MAE 06–20h, 95th pct |
|---|---|---|---|---|---|
| Feb–May | Jun–Jul (31 days) | 2.35 km/h | 9.2% | 1.81 km/h | 2.27 km/h |
| Apr–Jul | Feb–Mar (39 days) | 2.38 km/h | 9.2% | 1.80 km/h | 2.37 km/h |

The cut-offs below are set from these figures.

## Cut-offs

### Normal held-out days (each rung, against the naive profile on the same days)

| Result | Condition (all-day figures) |
|---|---|
| Pass | MAE ≤ 1.10 × naive MAE, and MAE ≤ 3.0 km/h, and MAPE ≤ 12% |
| Marginal | MAE ≤ 1.25 × naive MAE, and MAE ≤ 3.5 km/h, and MAPE ≤ 15% |
| Fail | anything else |

If the naive profile itself exceeds 3.0 km/h or 12% on held-out days, that is
reported as drift in the data, and the ratio test alone decides.

### Perturbed days (daytime, 06:00–20:00)

- **Is the day a test at all?** Only if the naive profile's daytime MAE on
  that day is above the 95th percentile of its daily daytime MAE over the
  normal held-out days. If not, the day is too close to normal to tell
  models apart, and it is reported as **uninformative**.
- **Pass:** the rung's daytime MAE on that day is ≤ 0.80 × the naive
  profile's.
- The demand change applied on a car-free day is one multiplier per day
  type, **fixed from public sources before the rung is run on that day** and
  recorded under Amendments with its source. It is never fitted to the
  perturbed day's speeds. Until it is recorded, no rung is run on a
  perturbed day.

### Verdict

| Verdict | Condition for the best rung above the naive profile |
|---|---|
| **Yes** | Pass on normal days, and pass on at least one informative perturbed day with no informative perturbed day failed |
| **Partly** | Pass or marginal on normal days, but perturbed days failed or uninformative |
| **No** | Fail on normal days |

A rung is kept only if it improves on the rung below it on the perturbed
days, or matches it on normal days with fewer numbers. Otherwise climbing
stops there.

## Tunable parameters

| Rung | Tunable parameters | Count |
|---|---|---|
| 1. Naive profile | None tuned. It stores 12 segments × 96 bins = 1,152 medians. | 0 |
| 2. Volume-delay curve | Hourly demand ratio per direction (2 × 24 = 48), plus one load scale per segment (12), less 2 for normalisation. | 58 |
| 3. UXsim corridor | Hourly inflow per direction (48), one capacity factor per segment (12), one corridor-wide signal green share (1). | 61 |

Fixed, not tuned:

- Free-flow speed per segment: median training speed between 00:00 and
  05:00.
- Volume-delay exponent: 4 (the standard BPR value). With no counts, the
  exponent cannot be told apart from the shape of the demand curve on normal
  days; it only matters when demand is scaled on a perturbed day, so it is
  fixed in advance.
- UXsim defaults for jam density and reaction time. Segment lengths from
  the speed data. Lane counts from the 2019-06-01 OpenStreetMap snapshot.

No rung may use more than 61 tuned parameters. Adding a parameter is an
amendment.

## Known limits

- Signal timings are not public. Rung 3 has one green-share number for the
  whole corridor, which is a stand-in, not a signal model.
- The flat daytime speeds and the small car-free-day change suggest the
  sensors may reflect signal delay and buses more than car congestion. If
  so, the perturbed-day test will come out uninformative or failed, and that
  is the Phase 1 finding.
- Motorbikes were 28% of vehicles at Calle 53 in 2024 and are not modelled
  separately.
- One or two perturbed days is a very small sample. A pass on them is
  encouraging, not proof.
- Calle 39 to Calle 40A has no speed segment.

## Amendments

### 1. Car-free-day demand multiplier — recorded 2026-12-30, before any perturbed-day run

Not a change to the plan: this fills in the number the plan said must be
recorded before a rung is run on a perturbed day. No rung has been run on
either car-free day.

**Primary multiplier: 0.74** (demand ratio on a car-free day ÷ normal day).

- Source: Secretaría Distrital de Movilidad sensors, car-free day of
  2 February 2023: vehicle volumes were 26% below a normal day. Reported by
  El Tiempo the same day:
  https://www.eltiempo.com/bogota/dia-sin-carro-y-sin-moto-balance-hasta-el-momento-738863
- It is the only *measured* volume change found. No measured volume figure
  was found for the 2019 or 2020 car-free days.

**Sensitivity multiplier: 0.55.** Reported next to the primary result; it
does not decide pass or fail.

- Source: the city's preview of the 2020 car-free day, 4 February 2020:
  "Circularán 42% menos carros y 86% menos motos." A projection; the method
  is not stated.
  https://bogota.gov.co/mi-ciudad/dia-sin-carro-y-sin-moto-en-bogota-pormenores-de-la-jornada
- Applied to the vehicle mix counted at Caracas × Calle 53 on 2024-09-26
  (light vehicles 1,188, motorbikes 641, all other classes 488, total 2,317
  per hour): (0.58 × 1,188 + 0.14 × 641 + 488) ÷ 2,317 = 0.55.
- This uses a 2024 count for the vehicle mix only. It does not set the
  level of demand, which still comes from the 2019 speeds.

**How it is applied**

- The same multiplier for both car-free days.
- It scales the hourly demand ratio in the hours that start inside the
  restriction: 05:00–19:59 on 2019-02-07 (restriction 05:00–19:30) and
  05:00–20:59 on 2020-02-06 (restriction 05:00–21:00). Other hours are
  unscaled.
- Scoring stays as planned: daytime, 06:00–20:00.

**Limits of these numbers**

- Both are city-wide, not measured on Av. Caracas, and neither is from the
  day being tested.
- Both count vehicles, with no weighting by vehicle size.
- The two differ widely (a 26% cut against a 45% cut). With the exponent
  fixed at 4, the prediction is very sensitive to this choice.
- The primary was chosen because it is measured. It is also the smaller
  cut, and so the one closer to the small speed change already seen for
  2019-02-07 during the audit. That is declared here so the choice can be
  judged.

**Context, not used as model input:** official same-day speed reports were
+24% in the morning on 2019-02-07 (26 to 31 km/h, city average) and +22%
over the day on 2020-02-06 (26 km/h).
- https://bogota.gov.co/asi-vamos/asi-avanza-el-dia-sin-carro-y-moto-2019
- https://bogota.gov.co/mi-ciudad/movilidad/balance-dia-sin-carro-2020
