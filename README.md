# Shockwave Lab

**Episode 1: Bogotá.** Live page: https://andreolf.github.io/corridor-sim/

Shockwave Lab is an open traffic lab: one city and one question per episode,
built only on public data, with the tests written down before the results.
This repository (`corridor-sim`) holds the first episode, an open,
reproducible traffic model of Bogotá. Nothing here is a product.

**Status: exploratory.** Nothing in this repository is a forecast or a
calibrated model. Phase 1 asked one question and the answer was "partly".

## The question

The question behind the project:

> Will Metro Line 1 (planned opening March 2028) ease Bogotá's traffic jams,
> and by how much?

**This repository does not answer that yet.** The aim is an open city model
that publishes a dated forecast of what the metro changes before it opens,
and a scorecard afterwards. A forecast like that is only worth publishing if
the model can first be shown to match measured traffic, so Phase 1 asked a
smaller question on one corridor:

> Can a simple model of Av. Caracas reproduce a normal weekday's measured
> speeds using only public data, and respond correctly to a day that is not
> normal?

The answer was "partly". Phases 2 to 4 were then built on 2027-01-01: a
city-wide model, a metro what-if scenario, and a public page with the method
for scoring it later. **The metro result is a what-if scenario, not a
forecast**, for the reasons given below.

## What was found

Full write-up: [docs/phase1-verdict.md](docs/phase1-verdict.md).

- **Normal weekdays, Av. Caracas (Calle 32–63).** A plain time-of-day
  profile predicts held-out weekdays (August–October 2019) with a mean
  absolute error of 3.15 km/h. A volume-delay model fitted from speeds
  scores 3.38 km/h: it matches the profile and adds nothing.
- **Car-free days, Av. Caracas.** Speeds on this stretch barely changed on
  the 2019 and 2020 car-free days, so those days could not test a model.
  Told that demand fell, the volume-delay model predicted a large speed-up
  that the sensors did not record.
- **Other corridors.** On the 2019 car-free day most corridors in the city
  did speed up (median +13%); Av. Caracas was near the bottom (+5.7%).
  See [docs/car-free-day-screen.md](docs/car-free-day-screen.md).
- **Calle 134 simulation.** A UXsim corridor on the street that responded
  most. On held-out normal weekdays it misses by 2.73 km/h against 2.41 for
  the plain profile (the first version missed by 6.20). On the 2019
  car-free day it beats the profile (4.58 against 7.53 km/h), but that is
  not a clean test, and on the 2020 one it only equals it (5.02 both). The
  simulator takes its link speeds from a fitted volume-delay curve, so it
  adds no predictive power of its own. See
  [docs/cl134-simulation.md](docs/cl134-simulation.md).
- **Clean re-test.** With the pass marks written down first, the frozen
  Calle 134 model was scored on April to October 2019, months it had never
  touched: 3.09 against 2.80 km/h, a ratio of 1.102 where a pass is 1.10.
  Marginal. See [docs/cl134-retest-results.md](docs/cl134-retest-results.md).
- **Unusual days.** With days, demand figures and pass marks written down
  first, the Calle 134 model beat the plain profile by the required margin
  on three of four documented unusual days (two car-free days and the first
  day of the March 2020 stay-at-home drill). It gets the direction right but
  speeds up too little, leaving errors of 5 to 8 km/h. See
  [docs/cl134-unusual-days-results.md](docs/cl134-unusual-days-results.md).
- **Phase 2, city-wide model.** A speed-response model on about 640 sensor
  segments, with no tuned parameters, beat the plain profile by the required
  margin on both clean test days: the March 2020 stay-at-home drill (ratio
  0.62) and the September 2022 car-free day (0.73). That is a pass by the
  marks set in advance. The two February car-free days, which had been looked
  at before and so did not count, give 0.83 and 1.19: the model is useful
  for large drops in traffic and unreliable for modest ones. On normal days
  it is the plain profile. See [docs/phase2-results.md](docs/phase2-results.md).
- **Phase 3, metro what-if.** No public figure was found for the share of
  car trips Metro Line 1 removes from its roads, so 5%, 10% and 20% are shown
  as assumptions. The model gives +0.1 to +0.5 km/h over the day on a base
  of 17.6 km/h. On those same roads the model did not pass on any of the
  three car-free days, so this is not a forecast. See
  [docs/metro-scenario.md](docs/metro-scenario.md); the frozen numbers are in
  [scenario/](scenario/).
- **Phase 4, public page and scorecard.** [site/index.html](site/index.html)
  is a static page with the measured city map, the test results and the
  scenario. `src/model/scorecard.py` holds the scoring method; it cannot be
  run until the metro is open and speeds for those months are published.
  Public speed data currently ends in November 2022.
- **The page.** A zoomable 3D map (MapLibre, OpenFreeMap tiles from
  OpenStreetMap) with the measured speeds as moving dots and bars, the
  metro line the city publishes, and an English and Spanish version
  (`?lang=es`). Side streets and buildings are there for orientation and
  carry no data.
- **More years, and 2025.** The page also plays a typical February weekday
  for 2019, 2020, 2021 and 2022. The sensor series stops in November 2022.
  The only later public speeds are one averaged weekday from Waze for
  September 2025: against September 2022 the metro's roads read 2.6 km/h
  slower while the rest of the city read 0.3 km/h faster. Two different
  instruments, so this is a rough comparison and nothing is fitted to it.
  2023, 2024 and 2026 are empty because nothing was published.
- **What is missing.** Vehicle counts for the same dates as the speeds, and
  signal timings. Neither was found in public sources. See
  [docs/data-audit.md](docs/data-audit.md).

The pass and fail cut-offs were written down before fitting, in
[docs/validation-plan.md](docs/validation-plan.md).

## Run it

Needs [uv](https://docs.astral.sh/uv/); it fetches Python 3.11 and the
pinned dependencies.

```bash
uv sync
make test    # unit tests
make all     # download the raw data and re-run every step
```

`make all` downloads about 2 GB of speed data from the city's open-data
services and takes a while. Single steps: `make ingest`, `baseline`, `vdf`,
`evaluate`, `perturbed`, `screen`, `sim`. Raw downloads go to `data/raw/`
and are not kept in this repository.

## Layout

```
src/ingest/   one download script per source
src/model/    baseline profile, volume-delay model, scoring, Calle 134 simulation
docs/         data audit, validation plan, results, verdict
dashboard/    tables and page source for the results page
tests/
```

## Data and attribution

Speeds are from the **Secretaría Distrital de Movilidad de Bogotá** (SDM):
the "Velocidades Bitcarrier" Wi-Fi/Bluetooth travel-speed datasets and
supporting layers, published as open data at
[datos.movilidadbogota.gov.co](https://datos.movilidadbogota.gov.co) under
the [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
licence. Source URLs, download dates and known defects are recorded in
[docs/data-audit.md](docs/data-audit.md).

The tables in `dashboard/data/` and the numbers in `docs/` are derived from
that data by the code in this repository (medians, errors, model output).
They are changed from the original and are not endorsed by the SDM. If you
reuse them, credit the SDM as the source of the underlying speeds.

## Licence

Code: [MIT](LICENSE). Data derived from SDM open data: CC BY 4.0, with the
attribution above.
