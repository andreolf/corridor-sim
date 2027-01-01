# One command re-runs the pipeline from raw downloads to figures: `make all`.
# `ingest` re-downloads only what is missing (about 2 GB on a first run).

.PHONY: archive-gtfs-rt all ingest baseline vdf evaluate perturbed screen sim retest unusual phase2 metro site dashboard-data test

all: ingest baseline vdf evaluate perturbed screen sim retest unusual phase2 metro

ingest:
	uv run python src/ingest/bitcarrier.py
	uv run python src/ingest/sdm_layers.py
	uv run python src/ingest/bitcarrier_citywide_hourly.py

baseline:
	uv run python src/model/baseline.py

# Fits on the training period only; reads no held-out day.
vdf:
	PYTHONPATH=src uv run python src/model/vdf.py

# Scores both rungs on the held-out normal weekdays (Aug-Oct 2019).
evaluate:
	PYTHONPATH=src uv run python src/model/evaluate.py

# Scores both rungs on the car-free days (validation plan, Amendment 1).
perturbed:
	PYTHONPATH=src uv run python src/model/perturbed.py

# Car-free-day screen across all corridors (naive profile only).
screen:
	PYTHONPATH=src uv run python src/model/carfree_screen.py

# Exploratory UXsim simulation of Calle 134 (downloads its speeds first).
sim:
	uv run python src/ingest/bitcarrier.py --months Febrero_2019 Marzo_2019 Febrero_2020 \
		--where "NAME_FROM='CL134'" --out data/raw/bitcarrier_cl134 --workers 1
	PYTHONPATH=src uv run python src/model/uxsim_cl134.py

# Clean re-test of the frozen Calle 134 model (docs/cl134-retest-plan.md).
retest:
	uv run python src/ingest/bitcarrier.py --months Abril_2019 Mayo_2019 Junio_2019 Julio_2019 \
		Agosto_2019 Septiembre_2019 Octubre_2019 \
		--where "NAME_FROM='CL134'" --out data/raw/bitcarrier_cl134 --workers 1
	PYTHONPATH=src uv run python src/model/cl134_retest.py

# Unusual-day test of the Calle 134 model (docs/cl134-unusual-days-plan.md).
unusual:
	uv run python src/ingest/bitcarrier.py --months Marzo_2020 Septiembre_2022 \
		--where "NAME_FROM='CL134'" --out data/raw/bitcarrier_cl134 --workers 1
	PYTHONPATH=src uv run python src/model/cl134_unusual.py

# Phase 2: city-wide model on the unusual days (docs/phase2-plan.md).
phase2:
	PYTHONPATH=src uv run python src/model/citywide.py

# Phase 3: Metro Line 1 what-if scenario (docs/metro-scenario.md). Not a forecast.
metro:
	PYTHONPATH=src uv run python src/model/metro_scenario.py

# Phase 4: data for the public site (site/index.html). Needs dashboard-data first.
site: dashboard-data
	uv run python src/ingest/waze_2025.py
	PYTHONPATH=src uv run python site/build.py

# Tables read by the results page (dashboard/index.html).
dashboard-data:
	uv run python src/ingest/bitcarrier_geometry.py
	PYTHONPATH=src uv run python dashboard/export.py

# Runs until stopped. Not part of `all`.
archive-gtfs-rt:
	uv run python src/ingest/gtfs_rt_archiver.py

test:
	uv run pytest -q
