# Bogotá corridor model — project brief

Working repo name: `corridor-sim` (brand name not decided; do not hard-code one).

## What this is

An open, reproducible traffic model of one Bogotá corridor, built on public data.
It is the first step of a possible larger project: an open city model that makes a
dated public forecast of what Metro Line 1 (planned opening March 2028) changes,
and later publishes a scorecard.

## Phase 1 goal (the only goal for now)

Answer one question with evidence:

> Can a simple model of Av. Caracas reproduce a normal weekday's measured speeds
> using only public data, and respond correctly to a day that is not normal?

Phase 1 ends with a short written verdict: yes, partly, or no, and why.

Av. Caracas is the starting candidate, not a commitment. The exact stretch,
direction and date range are chosen after the data audit (see task 1).

## Tasks, in order

1. **Data audit (go/no-go gate).** Find and download what is public for the
   corridor:
   - Speeds / travel times (Bitcarrier Wi-Fi/Bluetooth sensors) from the
     Secretaría Distrital de Movilidad open data
     (datos.movilidadbogota.gov.co, datosabiertos.bogota.gov.co,
     bogota.tumidata.org).
   - Vehicle counts ("aforos", "Conteo Vehiculos CGT").
   - TransMilenio GTFS and GTFS Realtime.
   - Road network from OpenStreetMap (via OSMnx).
   Write `docs/data-audit.md`: for each dataset the URL, licence, date range,
   time resolution, spatial coverage on the corridor, and gaps. Do this before
   any modelling. If a source cannot be found or downloaded, say so; do not
   substitute invented or synthetic data.

   The audit must also answer:
   - **Where do speed sensors and counts overlap?** Pick the stretch, direction
     and date range from that overlap. If they do not overlap anywhere on
     Caracas, that is the Phase 1 finding: stop, or propose another corridor.
   - **Does a "normal weekday" exist?** Metro Line 1 construction runs along
     Av. Caracas. Establish from public sources when lane and station closures
     began and where. Then choose one: pre-construction data, an explicit
     construction-state model, or a different corridor. Record the choice and
     the reason.
   - **What do the sensors measure?** Caracas has a segregated TransMilenio
     busway. Find out whether Wi-Fi/Bluetooth detections include bus
     passengers and how the publisher filters them. State whether the model
     covers mixed traffic only.
   - **GTFS Realtime has no history.** If the feed is public, start an archiver
     on day one (`src/ingest/`), because data only accrues from then on.
2. **Baseline.** From the speed data build a typical-weekday profile per segment
   (median by time of day) and plot it. This profile is also the **naive
   predictor** used in step 4.
3. **Model.** Build in rungs, simplest first, and stop climbing when a rung adds
   nothing:
   1. Naive profile (from step 2).
   2. Per-segment volume-delay curve fitted from counts and speeds.
   3. The corridor in UXsim (Python).
   Demand comes from counts where available.
4. **Calibrate and validate.**
   - **Before fitting**, write `docs/validation-plan.md`: the MAE and MAPE
     cut-offs for yes / partly / no, the list of tunable parameters and their
     count, and the train / held-out split. Do not change it after seeing
     held-out results; if it must change, record why.
   - Fit on one set of weekdays, test on a held-out set. Report error per
     segment and time of day (MAE and MAPE on speed).
   - Report every rung against the naive profile on the same held-out days. A
     model that does not come close to the naive profile on normal days has
     not passed.
   - Hold out at least one **perturbed day type** (día sin carro, a pico y
     placa change, a documented closure) and report it separately. The naive
     profile cannot predict these; this is where a model has to earn its keep.
     If no such day exists in the data, say so in the verdict.
5. **Verdict.** `docs/phase1-verdict.md`: what matched, what did not, what data
   is missing, and whether a full-city model looks feasible.

## Rules

- **No claim without data.** Nothing in this repo is called a "forecast" or
  "calibrated" until step 4 passes on held-out data. Until then outputs are
  labelled "exploratory".
- **Never fabricate data or fill gaps silently.** Missing data is a finding.
- **Reproducible.** One command re-runs the pipeline from raw downloads to
  figures. Pin dependencies. Record download dates and source URLs.
- **Raw data is immutable.** Keep downloads in `data/raw/` untouched; write
  derived files to `data/processed/` as Parquet.
- **Keep it small.** No web front end, no map UI, no signal optimisation, no
  satellite data in Phase 1. Those come later, if at all.
- Check each dataset's licence before committing it to a public repo; if
  unclear, commit the download script, not the data.

## Stack

- Python 3.11+, `uv` for environments (the system Python is older; let `uv`
  fetch the interpreter)
- UXsim (simulation), OSMnx (network), pandas + DuckDB + Parquet (data),
  matplotlib (figures), pytest
- Later, not now: Next.js on Vercel for the site, MapLibre + PMTiles for maps,
  SUMO for per-vehicle detail on corridors where signals and motorbikes matter

## Suggested layout

```
data/raw/          untouched downloads (git-ignored if large or licence unclear)
data/processed/    Parquet
src/ingest/        one script per source
src/model/         network build, simulation, calibration
notebooks/         exploration only; nothing the pipeline depends on
docs/              data-audit.md, validation-plan.md, phase1-verdict.md
tests/
```

## Known context

- Signal timing plans do not appear to be published openly. Do not assume them.
  Together with sparse counts this leaves the model under-determined, which is
  why the parameter count and pass thresholds are fixed in advance.
- The last public demand study found for Metro Line 1 dates from 2017. Newer
  ones may exist in lender or concession documents; not yet checked.
- Motorbikes are a large and growing share of Bogotá traffic and standard
  lane-based models handle them poorly. Note where this limits the result.
- Toy reference: a Nagel-Schreckenberg corridor demo already exists as a mockup.
  It is illustrative only and is not the model.

## Out of scope for now

Naming and branding, monetisation, other cities, the public calculator, NO2 or
CO2 validation, any MCP server or payments layer.
