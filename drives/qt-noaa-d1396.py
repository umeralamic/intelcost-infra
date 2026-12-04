"""D-1396, D-1445 (NOAA normals from NCEI's by-station archive, read from the data bucket), a quantity-table row
set. Since D-1445 the normals live in the bucket's `weather` area (release `0ce500c774c1`, `app/features/weather/
normals.py`); the `wx` tables and the ADS fallback are gone. Reads the archive the founder placed (the api's read-only
mount) and the bucket (GETs only); writes nothing and makes no request but the bucket's (the HTTP client is replaced
before anything runs). `./quantity-table.sh` runs it:

    docker compose exec -T api sh -lc "cd /srv && python drives/qt-noaa-d1396.py"

Worked by hand (D-1445's proof against the bench's `wx` tables before the drop, 2026-12-04):
    the archive rebuilds the live release: the builder (`normals_file.tables` over the archive and the bucket's source
        copies `weather/wx_station.csv` and `weather/zip_centroid.csv`, as of 2023-04-04) gives release `0ce500c774c1`,
        65 chunks, each chunk's sha256 the live manifest's.
    the live release: `weather/current.json` names `0ce500c774c1`; 9,248 stations, every one with 12 months (110,976
        month rows); 33,791 ZIP centroids; an unknown ZIP (00000) has none.
    reads: a station loaded from the archive (USW00014922), one first seeded (USW00012960) and one first fetched from
        ADS (US1OHFR0003) read 12 months each, and the nearest frost and snow series for a Houston point (29.98,
        -95.36) 12 months each, with no HTTP request.
    a tie: ZIP 02126 sits at the same distance from USC00190736 and USW00014753 (one place); the nearest, any station,
        is the lowest id, USC00190736, the bench service's own answer before the drop.
"""

import guard  # noqa: F401  (first: the protected projects refused before any read or write, D-667)

ARCHIVE = (
    "/test-data-local/weather/noaa/"
    "us-climate-normals_1991-2020_v1.0.1_monthly_multivariate_by-station_c20230404.tar.gz"
)
RELEASE = "0ce500c774c1"


def check(wrong: list[str], rid: str, got: object, want: object) -> None:
    if got != want:
        wrong.append(f"FAIL  {rid}: {got!r}, expected {want!r}")


def main() -> int:
    import hashlib
    import json
    import tempfile
    from pathlib import Path

    import httpx

    from app.core import publish, reference
    from app.features.weather import normals, normals_file, service

    class NoRequest(httpx.AsyncClient):
        def __init__(self, *_a: object, **_k: object) -> None:
            raise AssertionError("an HTTP request was attempted")

    real_client = httpx.AsyncClient
    httpx.AsyncClient = NoRequest  # type: ignore[misc]
    service.httpx.AsyncClient = NoRequest  # type: ignore[misc]

    wrong: list[str] = []
    rows = 0
    try:
        # 1. The archive rebuilds the live release, chunk for chunk.
        with tempfile.TemporaryDirectory() as tmp:
            stations = Path(tmp) / "wx_station.csv"
            zips = Path(tmp) / "zip_centroid.csv"
            stations.write_text(reference.read_text("weather/wx_station.csv"), encoding="utf-8")
            zips.write_text(reference.read_text("weather/zip_centroid.csv"), encoding="utf-8")
            built = publish.build(
                normals.AREA,
                normals_file.tables(Path(ARCHIVE), stations, zips),
                f"NCEI by-station archive {Path(ARCHIVE).name}; Census 2024 ZCTA gazetteer",
                "2023-04-04",
            )
        live = json.loads(reference.read_bytes(f"{normals.AREA}/{RELEASE}/manifest.json"))
        shas = {n: hashlib.sha256(b).hexdigest() for n, b in built.chunks.items()}
        live_shas = {c["name"]: c["sha256"] for c in live["chunks"]}
        check(wrong, "d1445-rebuild-release", (built.release, len(built.chunks)), (RELEASE, 65))
        check(wrong, "d1445-rebuild-chunks", sorted(n for n in shas if shas[n] != live_shas.get(n)), [])
        rows += 2

        # 2. The live release.
        check(wrong, "d1445-pointer", reference.current_release(normals.AREA), RELEASE)
        st = normals._stations()
        months = sum(len(normals.months(s)) for s in st)
        check(wrong, "d1445-stations-months", (len(st), months), (9248, 110976))
        zip_rows = sum(len(reference.rows(normals.AREA, f"{normals.ZIPS}/{d}")) for d in range(10))
        check(wrong, "d1445-zips", (zip_rows, normals.zip_point("00000")), (33791, None))
        rows += 3

        # 3. Reads with no request: the three stations, the Houston series.
        got = [len(normals.months(s)) for s in ("USW00014922", "USW00012960", "US1OHFR0003")]
        for flag in ("has_frost", "has_snow"):
            s = service._series(29.98, -95.36, flag)
            got.append(len(s["months"]) if s else None)
        check(wrong, "d1445-reads-no-request", got, [12, 12, 12, 12, 12])
        rows += 1

        # 4. A tie takes the lowest station id.
        lat, lon = normals.zip_point("02126") or (0.0, 0.0)
        check(wrong, "d1445-tie-lowest-id", normals.nearest(lat, lon)[0]["station_id"], "USC00190736")
        rows += 1
    finally:
        httpx.AsyncClient = real_client  # type: ignore[misc]
        service.httpx.AsyncClient = real_client  # type: ignore[misc]

    for w in wrong:
        print(w)
    print(f"NOAA normals from the archive, read from the bucket (D-1396, D-1445): {rows} rows, "
          f"{'all right' if not wrong else f'{len(wrong)} wrong'} (release {RELEASE})")
    return 1 if wrong else 0


if __name__ == "__main__":
    raise SystemExit(main())
