# Calle 134: unusual-day test plan

Written 2027-01-01, before the speeds for March 2020 and September 2022 on
Calle 134 were downloaded or looked at. Code frozen at `6577dfe`. Do not
change this file after the scores are seen; if it must change, record why
under Amendments.

## Question

On normal days the Calle 134 model is about 10% worse than the naive profile
(`cl134-retest-results.md`). The only reason to keep it is that it can
respond to a documented change in demand. Two car-free days have been scored
so far: one clear win (2019), one tie (2020). This plan adds every other
documented unusual day found in the months the sensors cover.

## Search (2027-01-01)

Sensor coverage is February 2019 to November 2022. Days searched for: car-free
days, lockdowns, strikes, and changes to the licence-plate restriction.

### Days that will be scored

| Day | What happened | Restricted hours | Demand multiplier | Source of the multiplier |
|---|---|---|---|---|
| Fri 2020-03-20 | First day of the city's stay-at-home drill ("Simulacro Vital") | 06:00 to 24:00 | **0.15** | Mayor's first report, 14:30 that day: "Cerca del 85% de la movilidad de la ciudad se ha reducido." https://bogota.gov.co/mi-ciudad/salud/coronavirus/minuto-minuto-bogota-esta-en-simulacro-vital |
| Thu 2022-09-22 | Car-free and motorbike-free day, Decreto 388 de 2022 | 05:00 to 21:00 | **0.74** | Same day type as 2019 and 2020; value fixed in `validation-plan.md`, Amendment 1. Decree: https://www.alcaldiabogota.gov.co/sisjur/normas/Norma1.jsp?i=128177 |

Notes on the multipliers:

- 0.15 is a statement about "mobility", not a vehicle count on this street.
  No count-based figure was found. It is used as published.
- For 2022 the city's preview projected 42% fewer cars and 86% fewer
  motorbikes
  (https://bogota.gov.co/mi-ciudad/movilidad/este-22-de-septiembre-vuelve-el-dia-sin-carro-y-sin-moto-bogota),
  the same shares behind the 0.55 sensitivity value in `validation-plan.md`.
  **0.55 is reported alongside and does not decide.**
- The city's balance for 2022-09-22 reported a city-wide average speed of
  23.3 km/h. That is an outcome. It is not used to set anything.
- By 2022 the weekday licence-plate restriction ran all day, so a normal
  September 2022 day already has fewer cars than a normal 2019 day. Whether
  0.74 still fits is part of what is being tested.

### Days reported alongside, not deciding

Weekdays of the national quarantine that followed the drill: 2020-03-24
(drill extended), 25, 26, 27, 30 and 31 March 2020. No separate demand figure
was found for them, so the drill's 0.15 is applied for all 24 hours. They are
scored and shown, but they do not count towards the result.

### Days found but not scorable

| Day | Why not |
|---|---|
| Thu 2019-11-21, national strike | The November 2019 speed file has broken segment IDs (`data-audit.md`). |
| Wed 2021-04-28, national strike | No published figure for the change in traffic was found; reports describe blockades and congestion, which is a loss of road capacity and not a demand change the model can be given. |
| All-day licence-plate restriction, from January 2022 | A lasting change of regime, not a day. No before/after traffic figure was searched for; left for later. |
| Car-free day 2021 | None was held (postponed under the health emergency). A date planned for July 2022 also did not happen. |

## Method (nothing is tuned on the test day)

- Model, fitting rule and settings exactly as in `src/model/uxsim_cl134.py`
  at `6577dfe`: two demand patterns per direction, free-flow speed from the
  fastest daytime hour of the training profile.
- **Training days.** March 2020: weekdays 2 to 13 March 2020. September 2022:
  all weekdays of September 2022 except the 22nd. Rows are kept by their own
  timestamp, not by file name.
- The naive profile is the hourly median of the same training days.
- The multiplier applies to the restricted hours; other hours are unchanged.
- Scored on 06:00 to 20:00, mean absolute error on hourly speed per segment,
  as everywhere else in this repo.
- A day is scored only if the training set has at least 5 days and the test
  day has at least half of its 168 daytime segment-hours. Otherwise it is
  reported as missing data.

## Pass marks

From `validation-plan.md`, unchanged:

- **Per day: pass** if "Simulation, demand × multiplier" has an error at or
  below **0.80 ×** the naive profile's error on that day. Otherwise fail.
- **Overall**, over the two deciding days here plus the two car-free days
  already scored (2019 pass at 0.61, 2020 fail at 1.00):
  - 3 or 4 passes of 4: the model responds to demand changes on this street.
  - 2 of 4: mixed; not shown.
  - 0 or 1 of 4: it does not.
  If a deciding day cannot be scored, the count is out of the days that can.

Reported next to the deciding number, without deciding: the fitted curve
alone, both predictions with demand unchanged, the 0.55 variant for 2022, and
the night free-flow variant.

## Amendments

None.
