# Data audit — Av. Caracas, Bogotá

Audit date: 2026-12-26. Everything here is **exploratory**. Nothing has been
modelled or calibrated.

## Verdict on the gate

| Question | Answer |
|---|---|
| Are public speeds available on Av. Caracas? | **Yes.** 15-minute Bitcarrier speeds, Feb 2019 to Nov 2022, 28 to 34 directional segments per month between Av. Primero de Mayo and Calle 80. |
| Are public counts available on Av. Caracas? | **Barely.** One intersection (Caracas × Calle 53), counted in September 2024 and September 2025. Nothing from 2019 to 2022 was found. |
| Do speeds and counts overlap? | **In space, at one point. In time, not for the Bitcarrier series.** The only same-period pair is a September 2025 Waze speed profile with the September 2025 counts, and that is one averaged weekday, not individual days. |
| Does a "normal weekday" exist? | **Only before the Metro works.** 2019 is the cleanest year. Closures on Caracas already appear in the 2022 closure layer, and mixed lanes have been shut in stages since 2025. |
| Do the sensors measure mixed traffic? | **Unknown, with one warning sign.** No method note was found, and a car-free-day check moved speeds by only about 6%. |
| GTFS Realtime | **Announced as public, but the host returned HTTP 403 to a scripted request.** No archiver has been started. |

**Go/no-go:** go for the baseline (task 2). **No-go for "demand comes from
counts"** on Caracas as the brief is written. Task 3 needs one of the
decisions listed under [Decisions needed](#decisions-needed) first.

## Proposed stretch, direction and dates

- **Stretch:** Av. Caracas, Calle 32 to Calle 63, about 3.2 km, six Bitcarrier
  segments in each direction. It contains the only count site (Calle 53), and
  all twelve segment IDs are present in every usable month from 2019 to 2022.
- **Direction:** both.
- **Dates for the baseline:** February to October 2019. This is before COVID
  and before any Metro closure found on Caracas. November 2019 is excluded
  (broken segment IDs, national strike on 21 November).
- **Perturbed days present in the data:** car-free days on 2019-02-07,
  2020-02-06 and 2022-09-22; the March 2020 lockdown; the May 2021 strike
  period (but that month is only 12% complete).

## Datasets

### 1. Bitcarrier speeds (Wi-Fi/Bluetooth)

| | |
|---|---|
| Publisher | Secretaría Distrital de Movilidad (SDM) |
| Catalogue | https://datos.movilidadbogota.gov.co (search "Velocidades Bitcarrier") |
| Access | One ArcGIS FeatureServer per month: `https://services2.arcgis.com/NEwhEo9GGSHXcRXV/arcgis/rest/services/Velocidades_Bitcarrier_<Mes>_<Año>/FeatureServer/0`. Two months are spelled `Bitcarrer` (Feb 2021, Nov 2021). |
| Licence | CC-BY-4.0 on every catalogue entry |
| Date range | Feb 2019 to Nov 2022, 46 monthly files |
| Time resolution | 15 minutes |
| Spatial unit | Directional segment between two sensors (`TID`), with line geometry. `NAME_FROM` is the road, `NAME_TO` is "from;to" cross streets. |
| Fields used | `TID`, `INICIO`, `FIN`, `VEL_PROMEDIO` (km/h), `DISTANCE` (m), `TYPE`, `NUMDISPOSITIVOS` (2022 files only) |
| Download | `src/ingest/bitcarrier.py` → `data/raw/bitcarrier/` |

Coverage on Av. Caracas (server-side statistics, segment rows only):

- 28 to 34 segments per month. Typical length 270 to 1,000 m; one 3.1 km
  segment south of Av. Primero de Mayo.
- Median share of 15-minute bins filled per segment is above 90% in 38 of 46
  months (one of those, July 2019, only because it holds duplicate rows).
- Mean of segment mean speeds drifts from about 25.7 km/h (Feb 2019) to about
  21.8 km/h (Nov 2022). The cause is not established.

Gaps and defects:

- **January 2019 and December 2022 are missing.** A January 2019 item is
  indexed by search engines but its ArcGIS item is not accessible.
- **November 2019 and May 2020:** the `TID` field does not hold segment IDs
  (grouping by it returns thousands of values). Not usable without repair.
- **July 2019** holds about twice the expected rows and runs to 9 August.
  The repeated rows are exact copies. Of its August rows, 30 differ from the
  August file (by at most 1.2 km/h); the baseline keeps the August file's.
- **June 2019 is half June 2020** (found 2026-12-29 while building the
  baseline). The file holds 1–15 June 2019, then 16–30 June 2020. So
  16–30 June 2019 is missing, and the baseline selects rows by their own
  timestamp, not by file name. Other months have not been checked for this.
- **No segment covers Calle 39 to Calle 40A** inside the proposed stretch.
- **May 2021** is about 12% complete.
- Several files spill into neighbouring months (for example July 2020 runs to
  31 August, April 2021 to 27 May, June 2022 to 5 July). De-duplicate on
  (`TID`, `INICIO`) across files.
- The segment set changes: 34 (early 2019), 30, 32, 24 to 28 (2021), 32
  (2022). 26 IDs are common to all of 2019 and 2022; 20 to all 44 usable
  months. Calle 13 to Calle 32 drops out in some months.
- `INICIO`/`FIN` are Bogotá wall-clock times stored as if UTC. Do not convert.
- 2019 files also carry `TYPE = 0` rows: whole-corridor aggregates (10.5 km).
  Exclude them.
- `COEF_BRT`, `COEF_MIXTO`, `VEL_MEDIA_BRT`, `VEL_MEDIA_MIXTO` exist as columns
  but are empty in both months inspected (Feb 2019, Oct 2022).

**What the sensors measure.** No published method note was found. A 2018
thesis reports 350 detectors, 65 of them inside TransMilenio stations, which
makes bus-passenger detections plausible. The empty BRT/mixed columns suggest
a split was planned and not published. One check on the downloaded data: on
the car-free day of Thursday 7 February 2019, the median 06:00–20:00 speed
across Caracas segments was 20.6 km/h, against 19.2 to 19.5 km/h on the other
three Thursdays that month. A corridor emptied of private cars and motorbikes
would be expected to speed up far more, unless signals dominate travel time
or the detections are mostly buses and taxis. This is one day and one month;
treat it as a flag, not a result. Task 2 should repeat it for 2020-02-06 and
2022-09-22.

### 2. Vehicle counts

**2a. Fixed sensors, "Conteo Vehiculos CGT".**
`.../Conteo_Vehiculos_CGT_Bogotá_D_C/FeatureServer/0`. Copyright text
"Secretaria Distrital de Movilidad"; no licence in the service. It holds
**20 sensor locations and no counts**. None is on Av. Caracas; the nearest
are Carrera 10 × Calle 19 Sur (about 0.9 km) and Av. Primero de Mayo ×
Carrera 8A (about 1.0 km). No public time series for these sensors was found.

**2b. Monitoring campaign 2024.**
`.../Volumen_promedio_hora_monitoreo_2024_V1/FeatureServer/0`. 218 sites, one
study date each, **average hourly volume by vehicle class** (not a time
series). On Caracas: Caracas × Calle 53 only, counted 2024-09-26:

| Class | Vehicles per hour (average) |
|---|---|
| Light vehicles | 1,188 |
| Motorbikes | 641 |
| TransMilenio | 290 |
| Bicycles on carriageway | 110 |
| Buses | 46 |
| Trucks | 40 |
| Intermunicipal | 2 |
| **Total** | **2,317** |

Motorbikes are 28% of all vehicles counted and 35% of light vehicles plus
motorbikes. A companion layer of ten "master" stations gives 1,236 light
vehicles per hour for the same site.

**2c. Monitoring campaign September 2025.**
`.../volumenes_monitoreo_habil_sept_2025/FeatureServer/0`. 84 sites, hourly
"average mixed volume" for a typical weekday. On Caracas: Calle 53 (24
hours) and Calle 3 Sur (6 hours). Twenty more sites lie within 600 m on
parallel or crossing roads. **Units are unclear:** values at Calle 53 run
from 2 to 63, which cannot be vehicles per hour given 2b. Timestamps look
like true UTC here, unlike Bitcarrier.

**2d. Historical count workbooks.** The hub lists 1,267 Excel files tagged
`Contratos_monitoreo_volumenes`, with file names dated 2004 to about 2009.
One is on Caracas (Calle 28, 2009). No licence stated. Too old for this
purpose; not downloaded.

**2e. Observatorio count viewer.**
https://observatorio.movilidadbogota.gov.co/indicadores/visualizacion-de-volumenes
is described elsewhere as offering one workbook per count for the master
stations, which could include earlier counts at Calle 53. **The site did not
respond on the audit date**, so this is unverified.

Licence for 2b and 2c: these services are public on the SDM ArcGIS
organisation but are **not catalogued on the open data hub and carry no
licence**. Commit the download script, not the data.

### 3. Other speed sources

| Layer | What it is | Use |
|---|---|---|
| `Velocidades_Waze_Bogota_Septiembre_2025_promhab_WFL1` | Hourly Waze speeds, typical weekday, September 2025. 40 Caracas segments, same IDs as Bitcarrier where they overlap. | The only speeds contemporaneous with counts. One averaged day, so no held-out days. During construction. |
| `Velocidades` | Speed by day type (weekday, Saturday, Sunday) and hour, 36 Caracas segments. Period not stated. | Reference only. |
| `Monitoreo_Indicador_Velocidad_Tramos` | AM/midday/PM corridor speeds, 2010–2011 on Caracas. | Too old. |

None is catalogued with a licence.

### 4. TransMilenio GTFS (static)

| | |
|---|---|
| Catalogue | https://datosabiertos-transmilenio.hub.arcgis.com (search "GTFS") |
| Access | Dated archives at `https://storage.googleapis.com/gtfs-estaticos/GTFS-<YYYY-MM-DD>.zip` |
| Licence | None stated on the items. The city cites Ley 1712 de 2014 (public information) but names no reuse licence. |
| Date range | 169 archives, 2020-01-24 to 2026-10-27. **Nothing for 2019.** |
| Checked | `GTFS-2020-02-05.zip` (0.5 MB): 621 routes, 7,793 stops, 470 of them in the corridor band. Latin-1 encoded. No `shapes.txt`, no `feed_info.txt`, one trip per route. Later archives are far larger (about 164 MB in 2022). |

Gap: the early feed describes routes and stop sequences, not a usable
timetable. It is of limited use for a mixed-traffic model in any case.

### 5. TransMilenio GTFS Realtime

- Announced as open in November 2026:
  https://bogota.gov.co/mi-ciudad/movilidad/2026-11/transmilenio-conecta-la-operacion-del-sistema-con-tecnologia-bogota
  The note points to https://datosabiertos.bogota.gov.co/organization/transmilenio,
  which returned HTTP 500 on the audit date.
- Third-party projects give the endpoints as
  `https://gtfs.transmilenio.gov.co/{positions,tripupdates,alerts}.pb`.
  **A plain scripted request to that host returned HTTP 403.** The official
  access route and terms were not confirmed.
- No history is published. **No archiver is running**, so no data is
  accruing yet.
- Update 2026-12-30: an archiver now exists (`src/ingest/gtfs_rt_archiver.py`)
  but **has archived nothing**. Plain requests from this machine still get
  HTTP 403 on all three feeds. Third-party projects report the feeds need
  no key, so the refusal may depend on the network or country the request
  comes from; this was not tested. The archiver does not disguise itself as
  a browser. The official announcement points to
  `datosabiertos.bogota.gov.co/organization/transmilenio`, which returned
  HTTP 500 during the audit, and no official page listing the feed URLs or
  their terms was found.
- Licence: not stated.

### 6. Road network (OpenStreetMap)

- Licence: ODbL. Access via OSMnx / Overpass.
- Av. Caracas is tagged `name=Avenida Carrera 14` or `Carrera 14`; the busway
  is a separate set of ways named `TransMilenio`. A search for "Caracas" by
  name finds almost nothing.
- **Today's map reflects the Metro works:** 11 of 33 mixed-traffic ways in the
  corridor box are `highway=construction`, as are 34 busway ways.
- A snapshot at 2019-06-01 (Overpass `[date:]` query) returns the corridor as
  `highway=trunk`, mostly `lanes=2` per direction, with `maxspeed=30` on 97 of
  233 ways and missing on the rest. Lane counts are missing on 36 ways.
- Consequence: build the 2019 network from a dated snapshot, not from current
  data. Lane counts and speed limits need checking against imagery or the SDM
  "Malla Vial Integral" layer.

### 7. Supporting layers (downloaded to `data/raw/sdm/`)

| Layer | Content | Licence |
|---|---|---|
| `Red_Semaforica_de_Bogota` | 3,384 signalised intersections with controller type, number of phases and signal groups. 124 on Av. Caracas. **No timings.** | CC-BY-4.0 (hub entry "Red Semafórica de Bogotá") |
| `Desvìo_Metro_Vigentes` | 131 Metro detour lines with start and end dates; earliest start 2023-05-06, latest end 2027-02-07. | None stated |
| `Cierres_PMT_2022` | 143 closure lines from traffic management plans; 28 mention Caracas, including full closure of the western mixed carriageway between Calle 3 and Calle 4. | None stated |

## Is there a normal weekday?

Dates gathered from public announcements. Years marked "inferred" were not
shown on the page.

| Date | Event on Av. Caracas |
|---|---|
| 2022 | Traffic-plan closures already recorded on Caracas (closure layer above). Exact dates not in the layer. |
| 2023-04-13 | North access of Calle 72 station closed for the Calle 72 interchange. |
| 2025-02-18 | Mixed traffic excluded between Calle 1 and Calle 11 for utility relocation ahead of the viaduct. |
| May–Aug 2025 (inferred) | Stations Calle 26, Marly, Calle 63 and Calle 72 closed in sequence. |
| 5 July 2025 (inferred) | Mixed lanes closed between Calle 45 and Calle 53 for about 16 months. |
| 2025-12-23 | Busway closures near Calle 59. |
| Dec 2026 | Calle 72 access closures continuing into January 2027. |

**Choice: pre-construction data (2019).** Reason: it is the only period that
is both before COVID and before any closure found on the corridor. The cost is
that no counts exist for that period.

Not checked: whether utility-relocation works affected Caracas in 2021–2022
beyond what the closure layer shows.

## What could not be found or downloaded

- Counts on Av. Caracas for 2019–2022.
- Time series from the 20 fixed count sensors.
- Bitcarrier data after November 2022, and for January 2019.
- Any note on how Bitcarrier separates busway from mixed-traffic detections.
- Signal timing plans (as the brief expected).
- GTFS Realtime (403), the city portal's TransMilenio page (500), the
  Observatorio count viewer (no response), and the CKAN search API on
  datosabiertos.bogota.gov.co (returned non-JSON or timed out).
- bogota.tumidata.org was not reached in this audit.

## Download status

| Source | Script | Status on 2026-12-26 |
|---|---|---|
| Bitcarrier, Av. Caracas rows | `src/ingest/bitcarrier.py` | Complete 2026-12-26: 46 of 46 monthly files, 4,111,152 rows, 2.0 GB as raw JSON lines. Each file's row count was checked against the server's count. Per-month rows and download times are in `data/raw/bitcarrier/manifest.json`. |
| SDM supporting layers | `src/ingest/sdm_layers.py` | Done, 8 layers. |
| GTFS static | manual `curl` | One archive (2020-02-05). No script yet. |
| OSM | none | Queried, not saved. |
| City-wide hourly speeds, Feb 2019 and Feb 2020 | `src/ingest/bitcarrier_citywide_hourly.py` | Server-side hourly means per segment, 06:00–20:00, for the car-free-day screen. |
| GTFS Realtime | `src/ingest/gtfs_rt_archiver.py` | Written 2026-12-30. Refused with HTTP 403; nothing archived. |

`data/raw/` is git-ignored. Only Bitcarrier and the signal layer carry an
explicit open licence.

## Decisions needed

1. **Where demand comes from.** **Decided 2026-12-29: option (a).** Demand is
   estimated from the 2019 speeds; no counts are used. What this limits is
   set out in `validation-plan.md`. The options were:
   - (a) Keep 2019 on Caracas and treat boundary inflow as a fitted
     parameter. This makes the under-determination worse and must be counted
     in the validation plan.
   - (b) Use September 2025: Waze speeds with the Calle 53 counts. Same
     period, but one averaged day, hourly, during construction, with unclear
     count units.
   - (c) Ask SDM for the fixed-sensor series and for counts at Calle 53 in
     2019–2022 (a formal information request), and check the Observatorio
     viewer when it is back.
2. **GTFS Realtime access.** Confirm the official endpoint and terms before an
   archiver is written.
3. **Whether Caracas stays the corridor.** The speed data is good; the count
   data is not. Master count stations exist on Autopista Norte × Calle 127 and
   Av. 68 × Calle 26, both with Bitcarrier coverage, but their counts are
   also from 2024–2025.

## Sources

- SDM open data hub: https://datos.movilidadbogota.gov.co
- TransMilenio open data hub: https://datosabiertos-transmilenio.hub.arcgis.com
- Observatorio de Movilidad, count viewer: https://observatorio.movilidadbogota.gov.co/indicadores/visualizacion-de-volumenes
- Thesis on Bogotá ITS (sensor counts): https://es.scribd.com/document/724672046/Aguirre-Benavides-Siervo-Andres-2018
- Metro works on Caracas, Calle 1–11: https://www.metrodebogota.gov.co/noticias/traslado-redes-secundarias-inicia-construccion-del-viaducto-la-linea-1-del-metro-bogota-la
- Station closures: https://metrodebogota.gov.co/noticias/desde-mayo-obras-del-metro-habra-cierre-estaciones-transmilenio-la-av-caracas
- Lane closure Calle 45–53: https://www.lafm.com.co/actualidad/estaciones-de-transmilenio-en-la-av-caracas-tendran-cierre-345519
- Calle 72 station, 2023: https://www.transmilenio.gov.co/comunicaciones/noticias-de-transmilenio/comunicados-oficiales/estacion-calle-72-tendra-modificaciones-por-obras-de-la-primera-linea-del-metro-de-bogota
- December 2025 closures: https://www.infobae.com/colombia/2025/12/23/por-obras-de-la-linea-1-del-metro-de-bogota-habra-cierres-temporales-en-la-avenida-caracas-transmilenio-anuncio-cambios-en-su-operacion/
- Car-free day dates: https://bogota.gov.co/mi-ciudad/dia-sin-carro-y-sin-moto-decreto-045-del-5-de-febrero-del-2020 and https://bogota.gov.co/mi-ciudad/movilidad/el-22-de-septiembre-de-2022-habra-dia-sin-carro-y-sin-moto-en-bogota
- GTFS Realtime announcement: https://bogota.gov.co/mi-ciudad/movilidad/2026-11/transmilenio-conecta-la-operacion-del-sistema-con-tecnologia-bogota

## Addendum 2026-12-31: Calle 134 speeds

Downloaded for the exploratory simulation (`src/model/uxsim_cl134.py`):
Bitcarrier 15-minute rows with `NAME_FROM = 'CL134'` for February 2019,
March 2019 and February 2020, same services and licence (CC-BY-4.0) as the
Caracas download, into `data/raw/bitcarrier_cl134/` (manifest there).
Twelve segments (TYPE 1) between Carrera 7 and Carrera 58, six per
direction, 249 m to 1,268 m long.

- Gap: no rows for 12:00-13:00 on 7 February 2019 on any Calle 134 segment,
  and none for 13:00-14:00 on two of them.
- Counts: no 2019 or 2020 counts on Calle 134 were found. The 2024 average
  hourly volume layer has two points on it (Carrera 59 and Carrera 7), one
  average value each, no hourly profile. Not used.
- The manifest entry for February 2020 was rebuilt from the files after a
  concurrent download overwrote it.

## Addendum 2026-12-31: Calle 134 speeds, April to October 2019

Downloaded for the clean re-test (`cl134-retest-plan.md`) with
`src/ingest/bitcarrier.py --where "NAME_FROM='CL134'"`, same source and
licence (CC BY 4.0) as above. Rows per monthly service: April 20,708; May
33,542; June 38,970; July 75,475; August 40,801; September 39,839; October
39,959. Download times and URLs are in
`data/raw/bitcarrier_cl134/manifest.json`.

Gaps and defects, none filled:

- April has about half the rows of a full month.
- The "June 2019" service yields only 9 usable June 2019 weekdays for this
  street; as on Av. Caracas, about half of the file is dated June 2020.
- The July service has almost twice the rows of a month and spills into
  August; rows are kept by their own timestamp and de-duplicated.

## Addendum 2027-01-01: Calle 134 speeds, March 2020 and September 2022

Downloaded for the unusual-day test (`cl134-unusual-days-plan.md`), same
source, script and licence (CC BY 4.0). Rows per monthly service: March 2020
39,343; September 2022 40,108. Download times and URLs are in the manifest.

- All twelve segments are present in both months. September 2022 also holds
  two segment IDs (1000645, 1000646) that the model does not use.
- March 2020 runs from 1 March to 1 April. On 26 March 2020 fewer than half
  of the daytime segment-hours are present, so that day is not scored.
- Unusual days searched for and their sources are listed in the plan. The
  21 November 2019 strike cannot be used (broken November 2019 file); no
  car-free day was held in 2021.

## Addendum 2027-01-01: city-wide data for phases 2 to 4

- **City-wide hourly speeds** for March 2019, March 2020 and September 2022
  were added to `src/ingest/bitcarrier_citywide_hourly.py` (server-side
  hourly means, 06:00 to 20:00; same source and licence). Row counts and
  URLs are in that folder's manifest.
- **Segment shapes**: `src/ingest/bitcarrier_geometry.py` keeps one line per
  segment ID, 703 in all. Two segments with speeds have no shape.
- **Metro roads**: of the 48 sensor segments on the roads Line 1 follows,
  only 33 have September 2022 speeds; Av. Villavicencio has none. Not filled.
- **Metro alignment**: the OpenStreetMap download failed on this date, so
  the metro roads were picked by road name and cross streets from the speed
  data (`src/model/metro_scenario.py`).
- **Metro demand**: no public figure was found for the share of car and
  motorbike trips Line 1 removes from its roads. Conpes 3900 gives city-wide
  totals; the 2017 socio-economic evaluation on metrodebogota.gov.co did not
  load. Recorded as missing.

## Addendum 2027-01-01 (later the same day): more years for the public page

- **February 2021 and February 2022**, city-wide hourly speeds, were added to
  `src/ingest/bitcarrier_citywide_hourly.py` (same source and licence; the
  2021 service name is spelled `Bitcarrer` at the source). 28 daily files
  each: 262,063 and 257,326 hourly rows. They feed the year-by-year view on
  the page and no test. The model code reads every downloaded month but
  each test picks its days by date, so earlier results do not change.
- **No car-free day fell in either month.** The 3 February 2022 edition was
  postponed (Semana, "¿Por qué no hubo día sin carro en Bogotá el jueves 3 de
  febrero?"). In February 2021 pandemic rules were still in force: zone
  quarantines until 2 February and "pico y cédula" after that
  (bogota.gov.co, "Continúa pico y cédula en Bogotá. Febrero de 2021").
- **Services list re-checked.** The publisher's ArcGIS folder lists Bitcarrier
  speed services for 2019 to 2022 only. The only later speed layer is
  `Velocidades_Waze_Bogota_Septiembre_2025_promhab_WFL1`, already noted
  above. Nothing for 2023, 2024 or 2026.
- **The Waze layer is now downloaded hour by hour** with
  `src/ingest/waze_2025.py` into `data/raw/waze_2025/` (22,692 rows, 1,171
  segment IDs, 24 hours; 235 IDs have a single row with no hour). No licence
  is stated on the service, so the data is not committed and is not part of
  any published dataset. 607 segment IDs have both September 2022 sensor
  speeds and September 2025 Waze speeds, 27 of them on the metro's roads.
- **What the two Septembers show, and the limit.** Over segment-hours present
  in both: metro roads 17.1 to 14.5 km/h (-2.6), all other segments 20.9 to
  21.2 (+0.3). The two years come from different instruments, and the layer
  is one averaged weekday, so this is a rough comparison. The page shows these totals with that caveat and
  does not republish the layer's road-by-road values (no licence stated on
  the service or its catalogue entry). Nothing is fitted or tested on it.
- **Sizes**, counted from the downloads by `site/build.py`: 1,816,190
  city-wide hourly rows over 205 days in 7 months, standing for 7,082,663
  fifteen-minute readings; 4,111,152 fifteen-minute rows in the 46 monthly
  files in `data/raw/bitcarrier/`; 482,619 on Calle 134.
- **Metro alignment and stations exist on the city's server.** Services
  `PLMB` (one line, "Línea metro 1 Kennedy - Centro", from Decree 555 of
  2021) and `Estaciones_Metro` (16 station outlines) were found on the same
  ArcGIS folder. Neither states a licence. The public page reads them, and
  the September 2025 Waze speeds, live from that server in the reader's
  browser and does not copy them; if the server does not answer, the page
  shows the sensor data without them. The sensor stretches counted as metro
  roads are still the ones picked by road name and have not yet been
  checked against this alignment.
- **Base map for the public page (added 2027-01-01).** Streets, street
  names and building outlines are vector tiles from OpenFreeMap
  (tiles.openfreemap.org, no key, OpenMapTiles schema), built from
  OpenStreetMap data (ODbL); the credit is shown on the map and in the
  footer. They are loaded by the reader's browser, not stored here, and
  carry no traffic data: speeds exist only on the sensor stretches.
