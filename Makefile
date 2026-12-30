# One command re-runs the pipeline from raw downloads to figures: `make all`.
# `ingest` re-downloads only what is missing (about 2 GB on a first run).

.PHONY: all ingest baseline vdf evaluate perturbed test

all: ingest baseline vdf evaluate perturbed

ingest:
	uv run python src/ingest/bitcarrier.py
	uv run python src/ingest/sdm_layers.py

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

test:
	uv run pytest -q
