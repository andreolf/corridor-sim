# Kaggle write-up: draft, not published

Drafted 2027-01-01. Nothing has been uploaded. Publishing needs the owner's
Kaggle account and a yes.

## Recommendation

Publish a **dataset with a starter notebook and an open challenge**, not a
formal competition.

A competition needs answers nobody can look up. Every speed here is public
on the city's servers, so a leaderboard could be topped by downloading the
test days. An open challenge with the test rule written down is honest about
that and still gives people something to beat.

## 1. Dataset

- **Title:** Bogotá road speeds by hour, 2019 to 2022 (Shockwave Lab, Episode 1)
- **Subtitle:** Hourly speeds on about 750 stretches of main road, with
  car-free days and the first pandemic stay-at-home drill.
- **Licence:** CC BY 4.0, the licence of the source. Credit: Secretaría
  Distrital de Movilidad de Bogotá, Bitcarrier Wi-Fi/Bluetooth sensors.
- **Files**
  - `speeds_hourly.parquet`: segment ID, date, hour (06 to 19), mean speed in
    km/h, number of 15-minute readings behind it. 1,816,190 rows, 205 days:
    February and March 2019, February and March 2020, February 2021,
    February and September 2022.
  - `segments.csv`: segment ID, road, cross streets, length, line geometry.
  - `unusual_days.csv`: date, what happened, the traffic reduction reported
    by the city, and the source of that figure.
  - `metro_line1_scenario.csv`: the frozen what-if, dated 2027-01-01.
- **Left out on purpose:** the September 2025 Waze layer. Its service states
  no licence, so only the download script is shared.
- **Known gaps to state on the card:** November 2019 and May 2020 are broken
  at the source; no vehicle counts exist for the same dates; signal timings
  are not public; motorbikes are not separated; nothing was published for
  2023, 2024 or 2026.

## 2. Starter notebook

1. Load the hourly table and draw the typical weekday.
2. Build the benchmark: the median speed per segment and hour.
3. Score the benchmark on an unusual day.
4. Apply the speed-response model and score it the same way.
5. Show where it fails: 6 February 2020, and the metro's own roads.

## 3. The open challenge

> Predict hourly speed on every segment for a day when traffic was cut,
> using only ordinary days before it and the size of the cut.

- **Days:** 20 March 2020 (stay-at-home drill, about 85% less traffic) and
  22 September 2022 (car-free day, about 26% less).
- **Score:** mean absolute error in km/h over all segment-hours, divided by
  the benchmark's error on the same day. Under 1.00 beats the benchmark.
- **Numbers to beat:** 0.62 and 0.73, from a model with no tuned parameters.
- **The hard one:** 6 February 2020, where the same model scores 1.19 and
  nobody has explained why.
- **Rule:** the test day's own speeds may not be used. This cannot be
  enforced, which is why it is a challenge and not a ranked competition.

## 4. Wording to keep

- "Exploratory" throughout. Not "calibrated", not "forecast".
- The metro numbers are a what-if scenario with assumed demand shares.

## Still to do before publishing

- Write `speeds_hourly.parquet` and `unusual_days.csv` from the pipeline
  (one small export script).
- Owner creates the Kaggle dataset and links the repository and the page.
