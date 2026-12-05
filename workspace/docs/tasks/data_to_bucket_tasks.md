# F49 — Data out of the repo and the database: chunked files in the bucket (D-1436)

**Status (2026-12-04, D-1444, D-1445, D-1446):** **run 1 (weather) is Abdullah's, adopted** (api `b581189`: release
`weather/0ce500c774c1` read through `weather/current.json`, `normals.py`; migration `f20c9e4a7b31` drops `wx`), proved
equal to the bench (D-1445) and merged (api `d5a29f0`). D-1441's pinned releases are replaced by each area's
`current.json`. **Uploads are the session's** with the `local-access-account` key (D-1444 1: new keys only,
`--if-none-match "*"`, logged in `E:\Intelcost\upload-queue\UPLOAD-LOG.tsv`). The d1416 restore dump is in
(`seed/reference-20261203-d1416c8a2f61.sql.gz`, kept for good). Abdullah's flat copies under `wagecalc/`,
`equipment/`, `materials/` are source copies (byte-equal to the repo files), not releases: each area is published from
the **current bench tables** and his copies stay untouched (D-1446). **Runs 2–5 confirmed (D-1446), building in order.**
The rest of this status line is the history before 2026-12-04.

**Earlier status:** specced 2026-12-01; the founder's answers the same day (section 10). **Run 0 built 2026-12-01**
(D-1436 part c): `storage.put_data_new` / `put_data_pointer`, the chunk reader in `reference.py`, `app/core/publish.py`;
proved by publishing `_probe` (release `5e86fd5540e6`). **Migrations folded early 2026-12-02 (D-1439, D-1440; api 5aa3f8a,
91302e8):** the pushed baseline `d1319c4e8a21` stays; the 13 revisions above it are one schema-only delta `d1416c8a2f61`
(staging, at `d1319c4e8a21`, upgrades on it; no weather CSV read, so a fresh database's `wx` tables start empty until
run 1). Section 7's run-5 fold still drops the four schemas. **Uploads go through Abdullah (D-1440):** each run's files
in `E:\Intelcost\upload-queue\<run>\` with a manifest and the upload commands; new keys only, a dated key where a file
would be replaced (`current.json`); the run resumes after the founder confirms, the bucket checked against the manifest.
Push after each run's proof. The founder asked for runs 1–5 now. Run 1 (weather) next. **Repos:** api, infra (the app is unchanged: it already reads reference
data only through the api). **Decision:** D-1436 (the founder, 2026-12-01). **Supersedes:** D-1433's "table data
reaches a fresh database from `seed/reference.sql.gz`" and hard rule 15's "only Umer's IAM user writes the bucket" once
step 0 is proved.

## 1. The rule this builds

1. The repos hold code only. Every dataset lives in `s3://intelcost-data` (us-east-2).
2. Postgres holds customer data only (accounts, workspaces, projects, takeoffs, estimates, a workspace's own copies of
   library rows). No reference table, no seed rows, no cache of bucket data in Postgres.
3. The api and the workers read reference data at runtime from small chunk files in the bucket, through
   `app/core/reference.py`, cached in memory and on disk.
4. Each file is chunked so a request downloads only its slice: by **year** where the data has years, otherwise by
   **state**, **3-digit ZIP prefix**, **map tile**, **category** or **release**. Target: a chunk at most about 100 KB
   gzipped. A table under 50 KB in total stays one file (splitting it would cost more requests than it saves).
5. The api writes the bucket through boto3 (`app/core/storage.py`), only from an operator command or a platform-admin
   action, never from a customer request. Chunks are immutable: a write never overwrites or deletes an existing chunk.
   The only key that changes is an area's `current.json` pointer (section 3).

## 2. What the bucket lacks today (checked 2026-12-01)

The bucket holds 9 objects (1.6 MB). Eight runtime files match the repo byte for byte: the 5 classification templates,
`equipment/diesel_excise.csv`, `estimate/{state,city}_sales_tax.csv`. The ninth is `seed/reference.sql.gz`, cut
2026-11-23 at baseline `d1319c4e8a21` with 57 tables.

Bench (`intelcost`, head `d1416c8a2f61`) compared to that dump, row by row:

| Kind | Tables | What differs |
|---|---|---|
| **Not in the dump at all** | `wx.station` (9,248), `wx.normals` (110,976), `wx.zip_centroid` (33,791), `wx.normals_load`; `refdata.ref_oews` (9,544), `ref_oews_area` (528), `ref_oews_area_county` (3,222), `ref_county_cbsa` (1,915), `ref_eci` (110), `ref_bls_load` | weather (D-1331, D-1347, D-1396) and BLS (D-1382, D-1386, D-1392) came after the cut |
| **Values changed** | `eqlib.eq_fuel_weekly` (newer weeks), `eq_rental_tax_state` (9 states read since), `eq_class` (4 rows), `eq_change`, `eqlib.release`; `matlib.mat_default` (2 notes reworded), `matlib.release`, `release_audit` (12 → 21) | operator loads and corrections after 11-23 |
| **Timestamps only** (probably) | `public.ai_*`, `billing_plan`, `feature_flag`, `disposable_email_domain` | the dump was cut from a fresh database, so the load times differ. To be confirmed column by column in step 0 |
| Equal | the other 42 tables | |

**The export source is the bench database, not the 11-23 dump.** Staging (Abdullah) may hold its own edits: question
Q1.

## 3. The bucket layout

```
<area>/current.json                          the one mutable key per area: {"release": "<id>", "published_at", "by"}
<area>/<release>/manifest.json               immutable: every chunk's key, sha256, bytes, rows, columns, source, as_of
<area>/<release>/<chunk>.csv.gz              immutable: gzip level 9, mtime 0, no file name (deterministic, D-1399)
```

- **CSV, gzipped.** CSV keeps every value's exact text, so a Decimal is never rounded on the way. The header row names
  the columns. Null is `\N` (as in Postgres COPY); an empty field is an empty string; a value that is literally `\N`
  refuses the publish. (Built in run 0.)
- **A release id** is the first 12 hex digits of the manifest's sha256 (the manifest holds no date or id of its own),
  so the same data always gets the same id, a manifest proves itself, and a re-publish of unchanged data writes nothing.
  The publish time, the publisher (`--by`) and the previous release live in `current.json`. (Built in run 0.)
- **Reading:** a process reads `<area>/current.json` once when it starts. A change reaches a box on its next restart,
  as D-1433 already does for runtime files, so prices never move mid-session. A chunk is fetched by key, checked
  against the manifest's sha256 (a mismatch is an error, never used), cached on disk under its sha and memoised in
  process (LRU, 64 MB cap). Immutable chunks need no ETag check.
- **Pinning:** a project or workspace that is pinned to a release (equipment and materials already are) keeps reading
  that release's chunks, which never change.
- **Unreachable bucket:** read from the disk cache. With no cached copy, the read raises `ReferenceDataError`, which
  the route turns into a named Needs-attention or error message. A price is never quietly left out (D-1433's rule,
  kept).

## 4. The chunk plan, by area

Row and chunk counts are measured on the bench (2026-12-01). The gzipped sizes are estimates; each run's
`publish --dry-run` measures them, and a chunk over 100 KB gz is split before publishing.

| Area (prefix) | Table(s) today | Chunk key | Chunks | Typical / largest chunk |
|---|---|---|---|---|
| **weather/** | `wx.station` + `wx.normals` | a 2°×2° lat/lon tile: `tiles/<lat>_<lon>.csv.gz`, each station with its 12 months (a station row repeated per month) | 317 non-empty (measured) | 29 stations avg, 102 max; about 10 KB / about 60 KB gz |
| | `wx.zip_centroid` | 3-digit ZIP prefix: `zip/<zip3>.csv.gz` | 917 | under 1 KB |
| | (none) | `tiles/index.json`: the bounds of each non-empty tile | 1 | about 10 KB |
| **wagecalc/** | `ref_zip`, `ref_zip_county`, `ref_amf_zip`, `ref_zip_wd_county` | ZIP prefix: `zip/<zip3>.csv.gz` (one file per prefix, the 4 tables joined on zip) | 917 | 2–6 KB |
| | `ref_county`, `ref_amf_county`, `ref_county_cbsa`, `ref_oews_area_county` | state: `county/<state>.csv.gz` | 56 | under 20 KB |
| | `ref_oews` | **survey year**, then area: `oews/<year>/<area_code>.csv.gz` | 580 for 2025 | under 2 KB |
| | `ref_eci` | year: `eci/<year>.csv.gz` | 1 per year | under 1 KB |
| | the 17 small tables (craft, craft_rate, craft_soc, crew, crew_member, crew_scope_map, classification_crosswalk, state, state_suta, state_min_wage, wc_rate, payroll_tax, futa, edition, default_setting, oews_area, bls_load) | one file each | 17 | each under 50 KB |
| **equipment/** | `eq_class` (642 rows; 1.4 MB in the table, about 80 KB gz in all) | category: `class/<category>.csv.gz` | 18 | about 5 KB / 98 rows max |
| | `eq_production` | category | up to 18 | under 20 KB |
| | `eq_fuel_weekly` | **week, in a year folder**: `fuel/<year>/<week_of>.csv.gz`; a new week is a new chunk, never an overwrite | 1 per week | under 2 KB |
| | the 18 other `eqlib` tables (ew_*, eq_reference, eq_source, eq_setting, regions, rental tax, soil, transport, change, release) | one file each per release | 18 | each under 50 KB |
| **materials/** | `mat_item` (1,057), `mat_default` (1,171) | one file each per release (74 families, one of 519 rows: chunking by family would make 70 tiny files and one large one). Split by family only if a file passes 100 KB gz | 2 | measured in run 4 |
| | `mat_region_default`, `release`, `release_audit` | one file each | 3 | small |
| **platform/** | `disposable_email_domain` (19,8xx) | first character of the domain: `email-blocklist/<char>.csv.gz` (sign-up reads one) | 36 (measured) | under 10 KB |

**Nearest weather station:** the point's tile plus its 8 neighbours (at most 9 chunks; usually 1 to 4 exist), with the
nearest station inside the tiles' 2° reach proved by distance; a point with no station within its 9 tiles widens to
the next ring. Same answer as today's SQL nearest (proved in step 1 for all 33,791 ZIP centroids).

**Not data (stays in Postgres, question Q3):** `ai_price`, `ai_pack`, `ai_regime`, `ai_model_choice`, `billing_plan`,
`billing_tier_rule`, `billing_country_tier`, `feature_flag`. These are configuration that the platform admin edits in
the app, not datasets. Recommendation: they stay.

## 5. Writers that move to the bucket

| Writer today | Becomes |
|---|---|
| `weather/normals_file.py` (NOAA archive → `wx.normals`) | `weather/build.py`: the archive (the one placed in `test-data-local/weather/noaa/`) → tiles and zip chunks → a new weather release |
| `weather/service.py:fetch_ads` (the ADS fallback writes `wx.normals`) | removed: all 9,248 stations are complete in the archive. A station that ever has no months gets a named Needs-attention message and no fallback call |
| `wagecalc/bls_load.py`, `platform/bls.py` (Refresh) | write a new `oews/<year>/` set and a new wagecalc release |
| `worker/tasks/fuel.py` (EIA weekly) | writes `equipment/fuel/<year>/<week>.csv.gz` and publishes the equipment release that adds it (the publish step is Q2) |
| `materials/releases.py` (corrections) | a correction becomes a new materials release (the old one is kept; pinned projects are unchanged) |
| migrations `d1331`, `d1347`, `d1354` (`estimate_rule_arrival`), the baseline's data | gone in the fold (section 7) |

The publisher: `python -m app.core.publish <area> --from <db|dir> [--dry-run]`, run in the api container. It builds the
chunks, writes them under a new release id, verifies every chunk by reading it back (sha256 and a row-for-row Decimal
compare against its source, as D-1396 did), and only then writes `<area>/current.json`. `--dry-run` writes nothing and
prints the release id, the chunk count, the bytes, and the new and unchanged chunks.

## 6. Readers to rewrite (api only)

| Schema | Files that query it | References |
|---|---|---|
| `wx` | `weather/service.py`, `weather/normals_file.py` | 22 |
| `refdata` | `wagecalc/data.py`, `wagecalc/market.py`, `wagecalc/bls_load.py`, `platform/bls.py`, `wage_calculator/models.py` | 39 |
| `eqlib` | `equipment/{models,national,production,service}.py`, `worker/tasks/fuel.py` | 29 |
| `matlib` | `materials/{models,service,releases}.py` | 13 |

No customer table has a foreign key into these four schemas (checked on the bench), so dropping them breaks no
constraint. A customer row keeps its reference key (`equip_key`, `mat_key`, station id, zip) as plain text, and the
reader checks it against the chunk it reads.

Each area adds a small typed loader (`app/features/<area>/data.py`) that returns plain dataclasses from chunks, and the
SQL that joined reference tables is rewritten as Python over those rows. `wagecalc/data.py` already has a CSV path
(`_csv_rows`): its `database` source becomes `bucket`, and its `csv` source (local tools) reads the same chunks from the
disk cache.

## 7. Migrations: the schema-only baseline fold (the founder's choice)

**Superseded in part by D-1440 and D-1442 (2026-12-02):** the fold is already done (`d1319c4e8a21` baseline + the
schema-only delta `d1416c8a2f61`). Run 5 cuts no new baseline and stamps nothing: the drop is one revision on top of
`d1416c8a2f61`, so staging and the bench upgrade on it. Before the drop, the full seed dump at `d1416c8a2f61` goes to a
new dated key as the restore point; after it, a config-only dated dump. Items 2 to 4 below are kept as history.

The last step, after every area reads from the bucket:

1. One revision drops `wx`, `refdata`, `eqlib`, `matlib` and `public.disposable_email_domain`, after the publisher has
   proved each area's live release equal to the tables.
2. A new baseline is cut at that head, **schema only**: no `INSERT`, no file read, no `Path(...)`. The old chain
   (`d1319` … the drop) leaves `alembic/versions/`.
3. Every existing database at the drop's head is stamped to the new baseline: `alembic stamp <new>`. That covers the
   bench, `intelcost_fx` and staging; staging is Abdullah's (Q4).
4. `scripts/seed.py` and `seed/reference.sql.gz` are retired. A fresh database is `alembic upgrade head` alone. The
   bucket key is kept, never deleted, until the founder says so.

**Until the fold,** a fresh database still runs the old chain, which reads the weather CSVs. So the repo's data files
leave in the **same commit as the fold**, not before. Each area's run proves its bucket path, and the last run removes
the files and folds.

## 8. Repo files that leave (in the fold's commit)

- api `app/features/weather/seed/` (4), `app/features/equipment/seed/**` (about 60), `app/features/materials/seed/` (4),
  `app/wagecalc/seed/bls_refdata.json.gz`, `data/wagecalc/` (19), `alembic/data/disposable_email_blocklist.conf`,
  `app/features/classification/templates/` (5; already in the bucket, the repo copy is unused),
  `app/features/equipment/diesel_excise.csv`, `app/features/estimate/{state,city}_sales_tax.csv` (already in the
  bucket), `docs/wage-calculator/seed/` (4) and `docs/wage-calculator/crew-mapping/*.xlsx` (source material, to
  `wagecalc/source/`).
- `scripts/earthwork_starter_convert.py` reads `eq_class.csv` from the repo: it moves to reading the chunks or is
  retired (Q5).
- `alembic/baseline/schema.sql` is schema and stays (it is replaced by the new baseline).
- Git history still holds the files. History is not rewritten (D-1397 8).
- A new check in `gate-commit.sh api` refuses a commit that adds a data file under the api repo (csv, tsv, json.gz,
  xlsx, a `.sql` with `INSERT`, a `.conf` over 10 KB). The exceptions are config files, named in the script.

## 9. Runs, one area each

| Run | What | Proof |
|---|---|---|
| **0** | `reference.py` chunk reader (manifest, sha check, LRU, disk cache), `app/core/publish.py`, the bucket write check (Q2), hard rule 15 rewritten in CLAUDE.md | publish a test area `_probe/` to the bucket with the founder's yes for that key, read it back, then leave it (never delete without a yes) |
| **1** | **Done by Abdullah, adopted (D-1445):** release `0ce500c774c1`, `normals.py`, migration `f20c9e4a7b31`; proved equal to the bench on every station, month, ZIP and nearest (117 ties: lowest id, the bench's own answer); the QT's NOAA rows read the bucket (infra `11221af`). The original plan, for the record: **weather** (the pilot): the publisher from the bench tables, the reader, nearest by tiles, the ADS fallback removed | all 33,791 ZIP centroids: the nearest station and its 12 months equal today's SQL answer; the weather rows of the quantity table unchanged; one MCP smoke (a Houston ZIP's lost days) |
| **2** | **wagecalc + BLS. Built 2026-12-04 (D-1447):** release `629ece1bf2b8` from the bench's 27 `refdata` tables (39 chunks, 1.31 MB gz: each table one chunk or consecutive runs of its natural key under 90 KB, replacing section 4's 917 joined ZIP-prefix files); `tables.py` reader; `RefData`, `load_market`, the platform BLS card and the materials CBSA lookup switched; the BLS loader on a working copy (session temporary tables) publishing a new release without moving the pointer; `data/wagecalc/`, the BLS data file, the image copy and the two settings removed; the QT's BLS drive rewritten to the release | every county and ZIP rate the calculator returns is equal before and after, for a sample of 500 ZIPs across all states; the QT wage rows unchanged |
| **3** | **equipment. Built 2026-12-04 (D-1450):** release `faa53f323e9e` (22 `eqlib` tables, typed, 23 chunks, 168 KB gz; pointer created under D-1448 after the proof and the full QT; api 759913e). As planned: **equipment** (the fuel weekly writer included); restores d1324's seven rental-tax citations left out of the fold (D-1442); release ids 1–48 carried exactly, later releases higher; the unresolved equipment keys traced; JSON columns searched for stored keys (D-1443) | the QT's equipment and earthwork rows unchanged (headline 780,813.14); the fuel task writes one week; the seven citations read from the chunks equal the bench's |
| **4** | **materials. Built 2026-12-04 (D-1454):** release `62128903a313` (4 `matlib` tables, typed, 5 chunks, 46 KB gz; pointer created under D-1448 after the proof and the full QT; api 5ec6067). The release's id and its title "Q4 2026" unchanged; the 21 structure-part `mat_key`s traced (D-1443: their 9 readable uses unpriced before and after; the founder's workspaces left to run 5's copies). Publish moves the pointer itself (flagged). With it, D-1452 (pointers re-checked every 10 minutes) | the QT's material rows unchanged |
| **5** | **Built 2026-12-04 (D-1458, D-1460, D-1461; api 4ab1389):** restore dump `seed/reference-20261204T1450-d1454c3e8a51.sql.gz` (at the head of the day, `d1454c3e8a51`; the d1416 dump kept too), proved restoring (63 tables, 180,103 rows); migration `d1458b7e2c90` drops `refdata`, `eqlib`, `matlib` with the 21 audit rows moved to `library_release_audit`; config dump `seed/config-20261204-d1458b7e2c90.sql.gz` (9 tables, `disposable_email_domain` among them), `seed.py` by head; proved first on a scratch clone (D-1460) and then on the bench (prices byte-identical on throwaway copies of the founder's priced projects, the full QT passed both); the reference cache on volumes (D-1461). **Done 2026-12-05 (D-1462, api 1e33b0f), once left from run 5:** the platform blocklist (area `platform/`, release `a35097000148`; the admin's edits as `disposable_email_override`; migration `d1462e5b0c71`; config dump `seed/config-20261205-d1462e5b0c71.sql.gz`) and the data-file gate. Before that it read: the platform blocklist (`disposable_email_domain` stays a Postgres table, in the config dump; `alembic/data/disposable_email_blocklist.conf` is the one data file left in the api repo) and the data-file check in `gate-commit.sh`. The plan, for the record: **platform blocklist**; **before the drop**, the full seed dump at `d1416c8a2f61` as the new dated key `seed/reference-<YYYYMMDD>-d1416c8a2f61.sql.gz` (the restore point, never deleted without the founder's yes; D-1442); then **the drop** of `refdata`, `eqlib`, `matlib` and `disposable_email_domain` (`wx` already dropped by `f20c9e4a7b31`; a new head revising it, no stamp; `matlib.release_audit`'s 21 rows moved first to `public.library_release_audit`, erased to "Former member" on account deletion, D-1443), the config-only dump `seed/config-<YYYYMMDD>-<head>.sql.gz`, `seed.py` choosing the key by head, repo files out, the data-file check in gate-commit. Both keys through Abdullah's upload | (a) a fresh database migrated to `d1416c8a2f61` plus the full dump equals the bench's reference rows exactly, citations and weather included; (b) a fresh database at the new head plus the config dump and the bucket readers: the api starts, the QT full run 0 FAIL and to the cent. The F49 report tells Abdullah that the drop removes four schemas and gives the restore steps from the d1416 dump |

Each run follows the bench rules (hard rule 12): migration before code, founder-active before each save, locks, gates
through `gate-commit.sh`, reported windows.

## 10. Questions for the founder: answered 2026-12-01 (D-1436 part b)

- **A1.** The staging database is aligned with the revisions, so the **bench is the export source** for every area.
- **A2.** The api's `.env` keys write the bucket (proved 2026-12-01: a PUT of the new key
  `_probe/d1436-write-check.txt` with `If-None-Match: *` answered 200; the key is left in place). **Publishing `current.json` counts as the founder's yes** for that
  overwrite. Chunks are never overwritten or deleted.
- **A3.** The AI, billing and feature-flag tables **stay in Postgres**.
- **A4.** **Abdullah stamps staging** at the fold; run 5 hands him the exact command.
- **A5.** `scripts/earthwork_starter_convert.py` **reads the chunks through the one shared reader** (the equipment
  loader over `reference.py`), not a path of its own.
- **A6.** A publish reaches a box on its **next restart**.

The questions as asked:

- **Q1. The export source.** The bench is newer than the 11-23 dump (section 2). Is the bench the truth for every area,
  or does staging hold edits of its own (Abdullah) that need merging first?
- **Q2. Write rights and the pointer.** Do the keys in the api's `.env` have `PutObject` on `intelcost-data`? (So far
  the boxes' keys are read-only on named prefixes.) And does publishing a new `current.json` (the one overwrite)
  count as the founder's yes per D-1433, or does every publish need your yes?
- **Q3. Configuration tables.** Do the AI price, billing plan and feature flag tables stay in Postgres as
  configuration (recommended), or move too?
- **Q4. Staging's database.** The fold stamps staging. Does Abdullah run that, or should we hand him the command?
- **Q5. `scripts/earthwork_starter_convert.py`:** move it to the chunks, or retire it?
- **Q6. Cache refresh:** pointers are read at process start, so a publish reaches a box on its next restart (as
  today). Is that right, or should a box re-check every N minutes?
