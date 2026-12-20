"""D-1385 and D-1386 (items 1 and 2 of the 2026-12-02 night run), a quantity-table row set: BLS requests packed to 50
series, the wagecalc release that replaced the BLS data file (D-1447), and BLS called from the bench only. Through the
api's own loader on a working copy of the live release; read only (nothing is saved or published, no BLS request is made:
`httpx.post` and the publisher are replaced first). `./quantity-table.sh`
runs it:

    docker compose exec -T api sh -lc "cd /srv && python drives/qt-bls-d1386.py"

Worked by hand (DECISIONS D-1385, D-1386):
1. Packing: 34 mapped SOCs x median and p75 = 68 series an area. 171 metros = 11,628 series = 233 calls, every one of
   50 but the last (28); the D-1382 batches of 10 areas took 240 (17 x 14 + 2). A full survey (every area the refresh
   knows with no survey loaded: 528 defined, 51 states, national = 580) = 39,440 series = 789 calls, 790 with the one
   ECI and newer-survey call.
2. A packed load straddles areas: 3 areas = 204 series = calls of 50, 50, 50, 50, 4. Refused at the third call (the
   daily limit), it writes the 1 area whose 68 series were all asked in the first two (100 series), says why it
   stopped, and makes no more calls.
3. D-1447 (F49 run 2, replacing D-1386's data file): the live `wagecalc` release is the pointer's, its manifest lists the
   27 tables, every chunk read back from the bucket equals its manifest's sha256, and the working copy of its BLS tables
   (session temporary tables) holds the release's rows: published again untouched, it gives the same release.
4. A chunk with one byte changed is refused by its sha256 (the reader's check), never read.
5. Bench only: under staging settings (`ENVIRONMENT=staging`), production (`ENVIRONMENT=production`) and
   `PRODUCTION=true` on local, `calls_allowed` is False and `bls.series` and the refresh refuse with the bench-only
   words before any request (the key as the bench holds it); on the bench's own settings it is True. The script has
   no import or export any more (D-1447): `import` prints its usage and exits 2.
6. A refusal that quotes the key ("... allocated to the user with registration key <key> has been reached.") reads
   "... with registration key (the key) has been reached." once, the key nowhere; a refresh whose first call is refused
   says the areas still waiting are left (171 before the metro load), not none.

D-1392 (2026-12-03, item 1): OEWS from BLS's published May 2025 files (`test-data-local/wage/bls/oesm25ma.zip`,
`oesm25st.zip`), no BLS call:
7. (D-1399: the full verify of the published files left the QT. It runs on a load, `oews-file`, and on a Refresh only;
   the QT checks the loaded data against the data file instead, rows 3 and 10.)
8. The 171 metros came from the files: a load record of kind oews whose source names the files and "171 areas", 2,769
   rows, survey May 2025; median and p75 only: the metro rows carrying a mean stay the 295 the API loaded before.
   D-1399: the national's 34 rows verified equal to `oesm25nat.zip` (mean, median, p75): a second record, 34 rows,
   "BLS file oesm25nat.zip: national verified equal, none written"; the national still 34 rows, each with a mean.
9. Areas still to load for May 2025: 0 (the card's "0 still to load").
10. (D-1447: the data file is gone; row 3 checks the release instead.)
"""

import guard  # noqa: F401  (first: the protected projects refused before any read or write, D-667)

import contextlib
import hashlib
import io
import sys


def check(wrong: list[str], rid: str, got: object, want: object) -> None:
    if got != want:
        wrong.append(f"FAIL  {rid}: {got!r}, expected {want!r}")


def main() -> int:
    import httpx

    def no_request(*_a: object, **_k: object) -> None:
        raise AssertionError("a BLS request was made")

    httpx.post = no_request  # nothing below may reach BLS

    from sqlalchemy import text

    from app.config import settings
    from app.core import publish, reference, storage
    from app.database import sync_engine
    from app.wagecalc import bls, bls_load, tables

    def no_publish(*_a: object, **_k: object) -> None:
        raise AssertionError("the QT tried to publish")

    publish.publish = no_publish  # nothing below may write the bucket

    wrong: list[str] = []
    rows = 0
    with tables.working(sync_engine) as w:
        socs = bls_load.mapped_socs(w.conn)
        everything = bls_load.pending_areas(w.conn, None)

        # 1
        per_area = len(socs) * len(bls_load.PRICED)
        metros = [("M", f"{n:07d}") for n in range(171)]
        calls = bls_load.pack(bls_load.oews_ids(metros, socs, bls_load.PRICED))
        old = sum(-(-len(bls_load.oews_ids(metros[i:i + 10], socs, bls_load.PRICED)) // 50) for i in range(0, 171, 10))
        check(wrong, "d1386-pack-per-area", (len(socs), per_area), (34, 68))
        check(wrong, "d1386-pack-171", (len(calls), {len(c) for c in calls[:-1]}, len(calls[-1]), old), (233, {50}, 28, 240))
        check(wrong, "d1386-pack-full-survey", (len(everything), bls_load.calls_needed(len(everything) * per_area) + 1),
              (580, 790))
        rows += 3

        # 2
        asked: list[int] = []

        def fake_series(ids: list[str], start: int, end: int) -> dict:
            asked.append(len(ids))
            if len(asked) == 3:
                raise bls.BlsError("daily threshold reached for registration key (the key)")
            return {sid: [(str(end - 1), "A01", 20.0)] for sid in ids}

        written: list[tuple[int, int]] = []

        def fake_write(_conn: object, found: dict, area_count: int, _wanted: list, _source: str) -> int:
            written.append((area_count, len(found)))
            return len(found) // 2

        class _Engine:
            @contextlib.contextmanager
            def begin(self):
                yield None

        real_series, real_write = bls.series, bls_load._write_oews
        bls.series, bls_load._write_oews = fake_series, fake_write
        try:
            three = [("M", "0000001"), ("M", "0000002"), ("M", "0000003")]
            out = bls_load.load_oews_packed(_Engine(), three, socs, bls_load.PRICED)  # type: ignore[arg-type]
            sizes = [len(c) for c in bls_load.pack(bls_load.oews_ids(three, socs, bls_load.PRICED))]
        finally:
            bls.series, bls_load._write_oews = real_series, real_write
        check(wrong, "d1386-pack-straddle", sizes, [50, 50, 50, 50, 4])
        check(wrong, "d1386-packed-stop", (asked, out.calls, out.areas, written, out.rows),
              ([50, 50, 50], 2, 1, [(1, 68)], 34))
        check(wrong, "d1386-packed-stop-said", (out.stopped or "").startswith("BlsError: daily threshold"), True)
        rows += 3

        # 3 (D-1447)
        live = tables.version()
        # The pointer this box reads: its own (D-1532), else the shared one.
        pointer = reference._pointer_bytes(tables.AREA)[1].decode("utf-8")
        manifest = reference.manifest(tables.AREA, live)
        names = sorted({n.split("/")[0] for n in manifest.chunks})
        check(wrong, "d1447-release-live", (live in pointer, names == sorted(tables.SPECS), len(names)), (True, True, 27))
        differ = 0
        for chunk in manifest.chunks.values():
            data = storage.get_data_bytes(reference.chunk_key(tables.AREA, live, chunk.name))
            differ += hashlib.sha256(data).hexdigest() != chunk.sha256 or len(data) != chunk.bytes
        check(wrong, "d1447-release-chunks-equal-manifest", (len(manifest.chunks), differ), (len(manifest.chunks), 0))
        counts = {t: w.conn.execute(text(f"SELECT count(*) FROM pg_temp.{t}")).scalar() for t in tables.BLS_DDL}
        check(wrong, "d1447-working-copy-rows", counts, {t: len(tables.rows(t, live)) for t in tables.BLS_DDL})
        try:
            again = tables.publish_working(w, "qt")
            same = again is None
        except AssertionError:
            same = False  # it would have published: the copy differs from the release
        check(wrong, "d1447-working-copy-round-trip", same, True)
        rows += 4

        # 4
        some = sorted(manifest.chunks.values(), key=lambda c: c.name)[0]
        data = storage.get_data_bytes(reference.chunk_key(tables.AREA, live, some.name))
        bad = data[:-9] + bytes([data[-9] ^ 1]) + data[-8:]
        check(wrong, "d1447-chunk-tampered-refused", hashlib.sha256(bad).hexdigest() == some.sha256, False)
        rows += 1

        # 5
        def refusals() -> tuple[bool, str, str]:
            said = []
            for call in (lambda: bls.series(["OEUN000000000000047206108"], 2025, 2025),
                         lambda: bls_load.refresh(w)):
                try:
                    call()
                    said.append("not refused")
                except bls.BlsError as exc:
                    said.append(str(exc))
            return bls.calls_allowed(), said[0], said[1]

        words = "BLS wage data is loaded on the bench and published to the data bucket; this server reads it from there"
        env, prod = settings.environment, settings.production
        seen = {}
        try:
            for name, e, p in (("staging", "staging", False), ("production", "production", False),
                               ("local-production", "local", True)):
                settings.environment, settings.production = e, p
                seen[name] = refusals()
        finally:
            settings.environment, settings.production = env, prod
        check(wrong, "d1386-bench-only-refused", seen, {n: (False, words, words) for n in
                                                        ("staging", "production", "local-production")})
        check(wrong, "d1386-bench-allowed", (env, prod, bls.calls_allowed(), bls.has_key()), ("local", False, True, True))
        sys.path.insert(0, "/srv/scripts")
        import bls_load as script  # the script, not the module: /srv/scripts first

        with contextlib.redirect_stdout(io.StringIO()):
            gone = (script.main(["import"]), script.main(["export"]))
        check(wrong, "d1447-script-no-import", gone, (2, 2))
        rows += 3

        # 6
        secret = settings.bls_api_key.get_secret_value() if settings.bls_api_key else "no-key"

        class _Answer:
            def raise_for_status(self) -> None:
                return None

            def json(self) -> dict:
                return {"status": "REQUEST_NOT_PROCESSED", "message": [
                    f"Request could not be serviced, as the daily threshold for total number of requests allocated to "
                    f"the user with registration key {secret} has been reached."]}

        httpx.post = lambda *_a, **_k: _Answer()
        try:
            bls.series(["OEUN000000000000047206108"], 2025, 2025)
            said = "not refused"
        except bls.BlsError as exc:
            said = str(exc)
        finally:
            httpx.post = no_request
        check(wrong, "d1386-refusal-redacted-once", (secret in said, said),
              (False, "Request could not be serviced, as the daily threshold for total number of requests allocated to "
                      "the user with registration key (the key) has been reached."))

        def refused_fetch(*_a: object, **_k: object) -> dict:
            raise bls.BlsError("daily threshold reached")

        real_fetch = bls_load._fetch
        bls_load._fetch = refused_fetch
        try:
            out1 = bls_load.refresh(w)
        finally:
            bls_load._fetch = real_fetch
        latest = w.conn.execute(text("SELECT max(survey_month) FROM pg_temp.ref_oews")).scalar()
        waiting = len(bls_load.pending_areas(w.conn, latest))
        check(wrong, "d1386-refresh-refused-left", (out1.left, out1.calls, out1.oews, (out1.stopped or "")[:8]),
              (waiting, 0, 0, "BlsError"))
        rows += 2

        # 8-9 (D-1392, D-1399): what the published files loaded, from the release's tables only
        from datetime import date

        may25 = date(2025, 5, 1)
        conn = w.conn
        rec = conn.execute(text(
            "SELECT kind, rows, data_as_of, source LIKE '%, 171 areas' FROM pg_temp.ref_bls_load "
            "WHERE source LIKE 'BLS file %' ORDER BY id")).all()
        means = conn.execute(text("SELECT count(*) FROM pg_temp.ref_oews WHERE area_type = 'M' AND mean IS NOT NULL "
                                  "AND survey_month = :m"), {"m": may25}).scalar()
        national = tuple(conn.execute(text(
            "SELECT count(*), count(mean), count(median), count(p75) FROM pg_temp.ref_oews WHERE area_type = 'N' "
            "AND survey_month = :m"), {"m": may25}).one())
        verified = conn.execute(text(
            "SELECT count(*) FROM pg_temp.ref_bls_load WHERE kind = 'oews' AND rows = 34 AND data_as_of = :m AND "
            "source = 'BLS file oesm25nat.zip: national verified equal, none written'"), {"m": may25}).scalar()
        left = len(bls_load.pending_areas(conn, may25))
        check(wrong, "d1392-file-loaded-metros", ([tuple(r) for r in rec], means),
              ([("oews", 2769, may25, True), ("oews", 34, may25, False)], 295))
        check(wrong, "d1399-national-verified", (national, verified), ((34, 34, 34, 34), 1))
        check(wrong, "d1392-areas-left", left, 0)
        rows += 3

    for line in wrong:
        print(line)
    print(f"BLS packed calls, the wagecalc release and the published May files (D-1385, D-1386, D-1392, D-1399, D-1447): "
          f"{rows} rows, {'all right' if not wrong else f'{len(wrong)} wrong'} (171 metros 240 -> 233 calls; full survey "
          f"{len(everything)} areas 790 calls; release {live}, {len(manifest.chunks)} chunks equal to the manifest, the "
          f"working copy round-trips; national verified from its file; {left} areas left)")
    return 1 if wrong else 0


if __name__ == "__main__":
    raise SystemExit(main())
