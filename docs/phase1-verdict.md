# Phase 1 verdict — Av. Caracas, Calle 32–63

Written 2026-12-30. Everything here is **exploratory**. Nothing in this repo
is a forecast or a calibrated model.

## The question

> Can a simple model of Av. Caracas reproduce a normal weekday's measured
> speeds using only public data, and respond correctly to a day that is not
> normal?

## Verdict: partly

- **Normal weekday: yes, but a model is not needed for it.** A plain
  median-by-time-of-day profile predicts held-out weekdays to within about
  3 km/h. A volume-delay model matches it and adds nothing.
- **A day that is not normal: not shown.** The two car-free days in the data
  looked like ordinary days to the sensors on this stretch, so they could
  not test any model. Where the model did predict a change, it was wrong.

"Partly" is the label the validation plan assigns to this outcome: pass on
normal days, perturbed days uninformative. The plan was confirmed before
fitting and was not changed afterwards; its one amendment (the car-free-day
demand cut) was recorded before the perturbed days were scored.

## What was done

| Step | Output |
|---|---|
| Data audit | `data-audit.md` |
| Baseline profile, 12 segments, Feb–Oct 2019 | `figures/baseline_profile.png` |
| Validation plan, fixed before fitting | `validation-plan.md` |
| Rung 1 (naive profile) and rung 2 (volume-delay), held-out normal days | `heldout-results.md` |
| Both rungs on two car-free days | `perturbed-results.md` |
| Rung 3 (UXsim corridor) | **Not built.** See "Why the UXsim rung was skipped". |

Data: Bitcarrier Wi-Fi/Bluetooth speeds from the Secretaría Distrital de
Movilidad (CC-BY-4.0), 15-minute bins. Training 1 February to 31 July 2019
(112 weekdays); held-out 1 August to 31 October 2019 (63 weekdays).

## What matched

- **The daily shape is stable.** Free flow of 32–43 km/h at night, a sharp
  drop between 05:00 and 06:30, then 17–25 km/h until late evening.
- **Held-out normal days:**

  | Rung | Tuned numbers | MAE all day | MAPE all day |
  |---|---|---|---|
  | 1. Naive profile | 0 | 3.15 km/h | 14.6% |
  | 2. Volume-delay | 58 | 3.38 km/h | 15.6% |

  The volume-delay error is 1.073 times the naive profile's, inside the
  plan's 1.10 pass line. It gets there with 58 fitted numbers where the
  naive profile stores 1,152 medians.
- **One year on, the profile still holds.** On the 18 normal weekdays of
  February 2020 the naive profile's daytime error was 2.42 km/h.

## What did not match

- **Both rungs missed the plan's absolute caps** (3.0 km/h and 12%) on
  held-out days. Speeds in August to October 2019 were 1.0 to 1.4 km/h
  slower than the February–July profile, and more variable. The pass above
  rests on the plan's drift clause, which lets the ratio alone decide.
- **The car-free days did not move the sensors.** On 7 February 2019 the
  stretch was about 1.5 km/h faster than the profile; on 6 February 2020 it
  was slightly slower. The naive profile's daytime error on those days was
  2.41 and 2.51 km/h, below the 3.93 km/h needed for a day to count as a
  test.
- **The model's demand reading is wrong when demand changes.** With the
  published demand cut (× 0.74) the volume-delay rung predicted about
  30 km/h where about 20–22 km/h was observed: an error 3.6 to 4.2 times
  the naive profile's. With × 0.55 it was worse.
- **There is no rush hour in the data.** The fitted demand ratio is flat
  from 07:00 to 19:00 (0.90 to 1.02 of its 18:00 value).

## What this most likely means

Daytime speeds on this stretch do not appear to depend on how many private
cars and motorbikes are on the road. The official city-wide reports say
speeds rose 22–24% on those car-free days; on Caracas they barely changed.

Candidate explanations, **none tested here**:

- signal delay sets the daytime speed regardless of volume;
- the sensors pick up devices on TransMilenio buses in the segregated
  busway (the publisher's bus/mixed-traffic fields are empty in the data);
- taxis and buses, which keep running, fill the mixed lanes.

Whatever the cause, a volume-delay model, and any model whose main lever is
car demand, has nothing to explain on this corridor with this data.

## Why the UXsim rung was skipped

The brief says to stop climbing when a rung adds nothing. Rung 2 added
nothing over rung 1 on normal days, and no day in the data could show a
richer model doing better: the only perturbed days available are
uninformative. A corridor simulation would have had 61 fitted numbers, no
counts and no signal timings, and no test it could pass or fail.

## What data is missing

- **Counts in the same period as speeds.** Speeds run February 2019 to
  November 2022; the only counts on Caracas are at Calle 53 from 2024 and
  2025. Demand was therefore a ratio fitted from speeds, never vehicles.
- **Signal timings.** Not published. This is the leading suspect for the
  flat daytime speeds and cannot be checked.
- **What the sensors measure.** No public description of how bus passengers
  are filtered was found.
- **A perturbed day that perturbs.** Two car-free days is a very small
  sample, and neither moved the measurements. Closures from 2022 onwards
  exist but fall in the construction period.
- **Transit history.** Static GTFS starts January 2020. GTFS Realtime was
  announced as open in November 2026 but the host refused scripted requests
  (HTTP 403); **no archiver was started**, so no data has accrued.
- **Known defects in the speed files:** June 2019 is half June 2020,
  November 2019 and May 2020 have unusable segment IDs, January 2019 and
  December 2022 are missing, and Calle 39 to Calle 40A has no segment. Only
  the 2019 files and February 2020 were checked row by row.

## Limits of this verdict

- One 3.2 km stretch, one sensor type, nine months.
- The car-free-day demand cut came from city-wide figures for other years
  (a 2023 sensor reading and a 2020 projection), not from the days tested.
- Motorbikes (28% of vehicles at Calle 53 in 2024) are not modelled
  separately.
- The volume-delay exponent was fixed at 4. A much lower exponent would
  shrink the wrong prediction, but it would also predict almost no response
  to demand, which is the same finding in another form.
- Three sources did not respond during the audit and remain unchecked: the
  Observatorio count viewer, the city portal's TransMilenio page and its
  search API. `bogota.tumidata.org` was never reached.

## Does a full-city model look feasible?

**Not on this evidence, and not by this route.**

- A descriptive city-wide speed baseline looks feasible: the Bitcarrier
  data is open, dense and stable for 2019–2022.
- A model that predicts what a change does is not supported. On the one
  corridor tested, public data could not show a response to the largest
  demand change in the calendar, and the inputs such a model needs (counts
  alongside speeds, signal timings) are not public.
- Av. Caracas may be a poor first test: it has a segregated busway and is
  the Metro construction corridor. This verdict does not show the same
  result would hold elsewhere.

## If the work continues

In order of what would change the answer most:

1. **Run the car-free-day check on other corridors first.** It needs only
   the naive profile and the data already published. If some corridors do
   respond, model those; if none does, the sensors are the problem.
2. **Ask the Secretaría Distrital de Movilidad** what the Bitcarrier
   sensors measure on busway corridors, and for counts and signal plans
   covering 2019–2022.
3. **Settle GTFS Realtime access** and start the archiver, since that data
   only accrues from the day it starts.

## Follow-up after the verdict (2026-12-30)

The three steps above were taken up the same day. The verdict itself is
unchanged; this section records what they showed.

**1. Car-free-day check on other corridors: done.** See
`car-free-day-screen.md`. It uses hourly speeds and a same-month profile, so
its numbers are not comparable one-for-one with the Phase 1 test.

- On 7 February 2019, 42 of 45 corridors were unusual against their normal
  weekdays, and the median corridor was 13.2% faster. Several were 20–37%
  faster (Calle 134, Calle 127, Calle 100, NQS, Av. Circunvalar, Carrera 68,
  Calle 80).
- On 6 February 2020 the response was much weaker: 31 of 46 corridors
  unusual, median 3.5% faster. The reason for the difference between the two
  years is not known.
- Av. Caracas was near the bottom both times: +5.7% in 2019 and −0.1% in
  2020.
- A few corridors were slower on the car-free day (Calle 116, Carrera 9,
  Calle 26, Carrera 15). Not explained.

So the flat response is a feature of Av. Caracas, not of the sensors
everywhere. **This weakens the "not by this route" judgement above for
other corridors:** on corridors that did respond in 2019, a model would
have something to predict and a day that can test it. It does not change
the missing inputs (counts alongside speeds, signal timings).

**2. Request to the city: drafted, not sent.** `sdm-information-request.md`.

**3. GTFS Realtime: archiver written, nothing archived.** The host still
refuses plain requests from this machine with HTTP 403. See `data-audit.md`.

**4. Calle 134 simulation (2026-12-31): built, exploratory, not passed.**
`src/model/uxsim_cl134.py`, results in `cl134-simulation.md`. Calle 134 was
the corridor that sped up most on the 2019 car-free day, so it was used for
a first UXsim corridor (Carrera 7 to Carrera 58, twelve segments). There
are no counts for it on these dates, so demand is again estimated from
speeds.

- Normal weekdays: the simulation is much worse than the naive profile
  (held-out March 2019: 6.20 km/h against 2.41). It would fail the
  normal-day test in `validation-plan.md`.
- Car-free day 2019: with demand x 0.74 the simulation's error is 3.25 km/h
  against 7.53 for the naive profile. This is not a clean test: the rule
  for free-flow speed (fastest daytime hour) was chosen after these speeds
  had been seen. With night speeds as free flow the same model scores
  10.40, worse than naive.
- Car-free day 2020: 6.25 km/h against 5.02 for the naive profile. Worse
  than naive.
- The source has no Calle 134 data for 12:00 on 7 February 2019.

So there is now a running, animated simulation of one corridor, but it has
not earned the words "calibrated" or "forecast". Its queues switch on and
off too abruptly; real speeds change gradually, which points again at the
missing signal timings and counts. Nothing city-wide has been simulated.

**5. Calle 134 simulation, second version (2026-12-31): normal days marginal,
still exploratory.** The first version failed on normal days for a
structural reason. Each link's delay came from a bottleneck queue, which is
empty below capacity and grows without limit above it; measured speeds fall
gradually as load rises. Two changes were made:

- The volume-delay curve now has two hourly demand patterns per direction
  instead of one (120 fitted values instead of 60; the naive profile has
  288). With one pattern every link in a direction had to peak at the same
  hours. The number of patterns was chosen by leaving days out inside
  February: 3.41 km/h with one, 2.69 with two, 2.47 with three, against 2.39
  for the naive profile on the same days.
- UXsim no longer produces the delay. Each hour, each link's running speed
  is set to the curve's speed. The bottlenecks, and the extra tuned value
  that scaled them, are gone.

Results, daytime, from `cl134-simulation.md`:

- Normal weekdays, held-out March 2019: 2.73 km/h against 2.41 for the naive
  profile, a ratio of 1.13 (the first version: 6.20). On the ratio test of
  `validation-plan.md` that is marginal (pass is 1.10 or less). The naive
  profile's own MAPE is 14%, above the plan's 12%, so by the plan the ratio
  decides. The plan's cut-offs are for all-day figures; these are daytime.
- Car-free day 2019, demand x 0.74: 4.58 against 7.53 for the naive profile
  (the first version: 3.25). Still not a clean test, for the reason in
  item 4.
- Car-free day 2020: 5.02 against 5.02. No better than naive; the model
  predicts a larger speed-up (median 23.5 km/h) than was measured (21.4).
- March 2019 is no longer an untouched test for this corridor: the first
  version's March scores had been seen before the second was designed.

What this means: the simulator now reproduces the curve to within about
0.5 km/h, so it adds nothing to the volume-delay rung except moving
vehicles for the animation. By the rule in `CLAUDE.md` (stop climbing when a
rung adds nothing) the volume-delay curve is the model on this corridor. A
simulator would earn its place only with data that fixes queues: counts and
signal timings.

**6. Calle 134 clean re-test (2026-12-31): marginal, just short of a pass.**
Plan in `cl134-retest-plan.md`, written before the data was downloaded;
results in `cl134-retest-results.md`. The model of item 5 was frozen and
scored, with nothing refitted, on 134 normal weekdays from April to October
2019 that it had never touched.

- Daytime: 3.09 km/h against 2.80 for the naive profile, a ratio of 1.102.
  The pass line is 1.10, so this is marginal by two thousandths. The naive
  profile's own MAPE is 16%, above the plan's 12%, so by the plan this is
  drift and the ratio decided.
- The ratio is stable month by month (1.08 to 1.13), so the model does not
  degrade faster than the naive profile as the months move away from
  February. Both get worse together: the naive error rises from 2.41 in
  March to 2.80 over April to October.
- All day (not deciding): 6.18 against 3.38. The model is poor at night,
  because its free-flow speed is the fastest daytime hour and night speeds
  are higher. It should not be used outside 06:00 to 20:00.
- The "June 2019" file holds only 9 usable June 2019 weekdays for this
  street; the rest of the file is June 2020, as already found for Av.
  Caracas.

This confirms the March figure on clean data: on normal days the curve is
about 10% worse than simply replaying February. It is still a normal-day
result only, and nothing here is calibrated.

7. **Calle 134 unusual days (2027-01-01): three of four pass.** Days,
demand figures and pass marks were written in `cl134-unusual-days-plan.md`
before the two new months were downloaded; results are in
`cl134-unusual-days-results.md`. A day passes when the simulation's daytime
error is at most 0.80 times the naive profile's.

| Day | What | Demand | Naive MAE | Simulation MAE | Ratio | Result |
|---|---|---|---|---|---|---|
| 2019-02-07 | Car-free day | × 0.74 | 7.53 | 4.58 | 0.61 | Pass |
| 2020-02-06 | Car-free day | × 0.74 | 5.02 | 5.02 | 1.00 | Fail |
| 2020-03-20 | Stay-at-home drill | × 0.15 | 14.80 | 8.32 | 0.56 | Pass |
| 2022-09-22 | Car-free day | × 0.74 | 7.68 | 5.17 | 0.67 | Pass |

- By the plan, three of four means the model responds to demand changes on
  this street. Five quarantine weekdays scored alongside, with the same 0.15,
  give ratios of 0.49 to 0.53.
- The direction is right but the size is not. On all three passing days the
  model speeds up too little: median predicted against measured was 23.4 and
  27.2 (2019), 27.7 and 34.4 (drill), 23.7 and 28.8 (2022). Its daytime
  free-flow rule caps speed below what an emptier street reaches. Errors of
  5 to 8 km/h (about 20%) remain.
- The bar is low on these days. The naive profile cannot know the street has
  emptied, so a fixed speed-up beats it. Passing shows the response is
  useful, not that it is accurate.
- The 2020 car-free day remains unexplained: speeds barely moved and the
  model predicted a speed-up.
- Not scorable: the 21 November 2019 strike (broken file), the 28 April 2021
  strike (no published traffic figure; blockades are lost capacity, not a
  demand change), 26 March 2020 (under half the day's data). No car-free day
  was held in 2021.
- All of this is one street, with demand figures taken from city statements
  and not from counts here. Still exploratory; nothing is calibrated.

8. **Phases 2 to 4 (2027-01-01), built at the owner's request.** These go
beyond Phase 1 and do not change its verdict.

- *City-wide model* (`phase2-plan.md`, `phase2-results.md`): passes by its
  pre-set marks on both clean days (ratios 0.62 and 0.73). The two February
  car-free days, not counted because already seen, give 0.83 and 1.19. The
  model has no tuned parameters and is the naive profile on normal days.
- *Metro what-if* (`metro-scenario.md`): +0.1 to +0.5 km/h on the metro's
  roads for 5% to 20% fewer car and motorbike trips. The share is an
  assumption; no public figure was found. On those roads the model failed
  all three car-free days (0.81, 0.91, 1.23), so it is a what-if scenario
  and not a forecast.
- *Site and scorecard* (`site/`, `src/model/scorecard.py`): the scoring
  method is fixed; nothing can be scored before the metro opens and new
  speed data is published.

## Reproduce

`make all` re-runs everything from the raw downloads to the figure and the
result documents. `make test` runs the tests. Dependencies are pinned in
`uv.lock`.

`make all` was run end to end on 2026-12-31 (about two and a half minutes):
every step finished without error and every generated result document came
out identical to the committed one. The raw downloads were already on disk
and were reused, so that run did not re-test a first download from the
source (about 2 GB).
