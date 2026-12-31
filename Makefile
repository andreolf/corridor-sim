# One command re-runs the pipeline from raw downloads to figures: `make all`.
# `ingest` re-downloads only what is missing (about 2 GB on a first run).

.PHONY: archive-gtfs-rt all ingest baseline vdf evaluate perturbed screen sim dashboard-data test

all: ingest baseline vdf evaluate perturbed screen sim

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

# Tables read by the results page (dashboard/index.html).
dashboard-data:
	PYTHONPATH=src uv run python dashboard/export.py

# Runs until stopped. Not part of `all`.
archive-gtfs-rt:
	uv run python src/ingest/gtfs_rt_archiver.py

test:
	uv run pytest -q
