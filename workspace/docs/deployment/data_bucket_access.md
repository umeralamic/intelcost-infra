# Data bucket access: what each box reads and writes

The reference data bucket is `intelcost-data` (us-east-2, private). This is separate from the upload bucket, which holds
customer files, sheets and zoom tiles (`takeoff/...`). The api and its workers reach the data bucket only through
`app/core/storage.py`'s second client: `S3_DATA_BUCKET`, plus `S3_DATA_REGION` where it differs from `S3_REGION`, and
optionally `S3_DATA_ACCESS_KEY_ID` / `S3_DATA_SECRET_ACCESS_KEY`.

**Every prefix a box reads has to be in that box's policy before the code reaches it.** If one is missing, its reads get
403:
- Most readers fail closed: the route answers 500, or `ReferenceDataError` when nothing is cached.
- The disposable-mailbox check fails open: if `platform/` can't be read, every sign-up gets through.

## How an area is read

Each area is published by `app/core/publish.py` as immutable releases. A reader takes three steps:
1. Gets `<area>/current.json`, the area's pointer, with a HEAD for its ETag about once per process per key.
2. Gets that release's manifest, `<area>/<release>/manifest.json`.
3. Gets the chunks it needs, `<area>/<release>/<name>.csv.gz`.

Results are cached on disk (`REFERENCE_CACHE_DIR`) and in memory. Readers never list the bucket, so no box needs
`s3:ListBucket`.

Writes use two kinds of call:
- **A new release:** `storage.put_data_new` creates chunks and a manifest with `If-None-Match: *` and never overwrites.
- **A pointer move:** `storage.put_data_pointer` replaces `<area>/current.json`, the only object that is ever overwritten.

Nothing in the code deletes from the data bucket.

## Prefixes

| Prefix | Read by | What reads it | Written at runtime by |
|---|---|---|---|
| `weather/` (incl. `current.json`) | api | weather normals and seasonal factors (`features/weather/normals.py`) | nothing (operator publish only) |
| `wagecalc/` (incl. `current.json`) | api | wage rates and BLS figures (`wagecalc/data.py`, `features/platform/bls.py`) | api: platform BLS refresh (new release only, pointer not moved) |
| `equipment/` (incl. `current.json`) | api, worker | equipment library (`features/equipment/library.py`), weekly fuel prices (`worker/tasks/fuel.py`) | worker: weekly fuel refresh (new release **and** pointer move) |
| `equipment/diesel_excise.csv` | api, worker | state diesel excise (`features/equipment/fuel.py`), a plain file | nothing |
| `materials/` (incl. `current.json`) | api | material price library (`features/materials/library.py`) | api: materials Publish (new release and pointer move), Roll back (pointer move) |
| `platform/` (incl. `current.json`) | api | disposable-mailbox list at sign-up (`features/billing/blocklist.py`) | nothing (operator publish only; the admin's Add and Remove are database overrides) |
| `estimate/` | api | sales tax tables (`features/estimate/sales_tax.py`); `/health` HEADs `estimate/state_sales_tax.csv` | nothing |
| `classification/` | api, worker | classification templates (`features/classification/templates.py`), including when a project copy seeds a workspace's classifications on the worker | nothing |
| `seed/` | api box, operator step | `scripts/seed.py` on a fresh database: the restore and config dumps | nothing (operator upload only) |

The Roll back to previous release button (`features/platform/pointers.py`) moves the pointer of `materials/`,
`equipment/` or `weather/` only (`ROLLBACK_AREAS`), from the Activity and Material prices cards. It is never
`wagecalc/`: that pointer moves only on the founder's yes.

## Which box needs which

| Box | Read (GetObject, HeadObject) | Write (PutObject) |
|---|---|---|
| **api** | `weather/*`, `wagecalc/*`, `equipment/*`, `materials/*`, `platform/*`, `estimate/*`, `classification/*`, `seed/*` | `materials/*` (Publish: new keys under `materials/<release>/` and `materials/current.json`); `wagecalc/*` (BLS refresh: new keys under `wagecalc/<release>/`); `equipment/current.json` and `weather/current.json` (Roll back) |
| **worker** (default queue `celery`; runs beat's tasks) | `equipment/*`, `classification/*` | `equipment/*` (weekly fuel: new keys under `equipment/<release>/` and `equipment/current.json`) |
| **worker-pages** (`prepare`, `reads`) | none | none |
| **worker-previews** (`previews`: thumbnails, zoom tiles) | none | none |
| **worker-ocr** (`ocr`) | none | none |
| **beat** | none (it only schedules; the worker runs the task) | none |

Operator steps run inside the api container and need that box's write access, or a one-off key with it:
- `python -m app.core.publish`
- `python -m app.features.weather.normals_file`
- the equipment and wagecalc table commands
- `scripts/seed.py`

### If a box's role is read-only

If the api's role can only read, these fail on that box:
- materials Publish;
- Roll back to previous release;
- the platform BLS refresh.

If the worker's role can only read, the weekly fuel refresh fails. The equipment library then keeps the last week, and
the Needs attention card says so.

Granting PutObject on `<area>/*` doesn't open overwrites of releases. The code never writes an existing release key
(`If-None-Match: *`). A policy can also enforce this, with the `s3:if-none-match` condition on everything but
`*/current.json`.

## Example policy (api box)

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadReferenceAreas",
      "Effect": "Allow",
      "Action": ["s3:GetObject"],
      "Resource": [
        "arn:aws:s3:::intelcost-data/weather/*",
        "arn:aws:s3:::intelcost-data/wagecalc/*",
        "arn:aws:s3:::intelcost-data/equipment/*",
        "arn:aws:s3:::intelcost-data/materials/*",
        "arn:aws:s3:::intelcost-data/platform/*",
        "arn:aws:s3:::intelcost-data/estimate/*",
        "arn:aws:s3:::intelcost-data/classification/*",
        "arn:aws:s3:::intelcost-data/seed/*"
      ]
    },
    {
      "Sid": "PublishNewReleases",
      "Effect": "Allow",
      "Action": ["s3:PutObject"],
      "Resource": [
        "arn:aws:s3:::intelcost-data/materials/*",
        "arn:aws:s3:::intelcost-data/wagecalc/*",
        "arn:aws:s3:::intelcost-data/equipment/current.json",
        "arn:aws:s3:::intelcost-data/weather/current.json"
      ]
    }
  ]
}
```

HeadObject is authorised by `s3:GetObject`. The default worker gets the same read statement, cut down to `equipment/*`
and `classification/*`, and PutObject on `equipment/*`. No box gets `s3:DeleteObject` or `s3:ListBucket`.

## Before staging is promoted

1. Every row of the table above is in the staging boxes' roles.
2. On the api box, `GET /health` reports the data bucket readable. That only proves `estimate/` is readable.
3. One read of each area from the api box, for example by opening a project's estimate, weather and equipment, and the
   admin Material prices card.
4. On the worker, run the fuel catch-up task once (`catch_up_fuel_prices`). It does nothing while the newest week is 8 days
   old or less, but it does read `equipment/`.

The bench's own IAM user can read, and write new keys under, every prefix above. It can't read its own policy, so its
exact grants were checked by use, not by reading them (2026-12-05).
