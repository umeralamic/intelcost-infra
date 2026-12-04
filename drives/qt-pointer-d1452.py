"""D-1452 (every bucket reader re-checks its area's pointer every 10 minutes), a quantity-table row set.
Through `app/core/reference.py`'s own `current_release`, in the api container, on a made-up area `_qt1452`: the
bucket's answers for its pointer (the ETag and the body), the clock and the cache folder are stood in, so no
real pointer is read or moved and nothing is written outside a temporary folder. `./quantity-table.sh` runs it:

    docker compose exec -T api sh -lc "cd /srv && python drives/qt-pointer-d1452.py"

Worked by hand (DECISIONS D-1452):
1. The first read takes the pointer's release A: one download.
2. The pointer moves to B; 60 s later the box still reads A and asks the bucket nothing.
3. 601 s after the first read the box reads B: one ETag check and one download.
4. 10 more minutes with the pointer unchanged: B again, an ETag check and no download.
5. The bucket unreachable when the release is due a check: B kept, no error.
6. `forget` (a writer that just moved the pointer): the next read asks at once and takes C.
7. A moved pointer is picked up within 10 minutes for every area the readers use: equipment, materials,
   wagecalc and weather each read their release through the same `current_release`.
"""

import guard  # noqa: F401  (first: the protected projects refused before any read or write, D-667)

import tempfile
from pathlib import Path


def check(wrong: list[str], rid: str, got: object, want: object) -> None:
    if got != want:
        wrong.append(f"FAIL  {rid}: {got!r}, expected {want!r}")


def main() -> int:
    from botocore.exceptions import ClientError

    from app.core import reference, storage
    from app.features.equipment import library as equipment
    from app.features.materials import library as materials
    from app.features.weather import normals
    from app.wagecalc import tables as wagecalc

    area = "_qt1452"
    key = reference.pointer_key(area)
    state = {"release": "a" * 12, "etag": "e1", "down": False}
    calls = {"etag": 0, "get": 0}
    now = [1_000_000.0]
    real_etag, real_get, real_cache, real_clock = (
        storage.data_etag,
        storage.get_data_object,
        reference.cache_dir,
        reference._clock,
    )

    def etag(k: str) -> str:
        if k != key:
            return real_etag(k)
        calls["etag"] += 1
        if state["down"]:
            raise ClientError({"Error": {"Code": "503", "Message": "stood in"}}, "HeadObject")
        return str(state["etag"])

    def get(k: str) -> tuple[bytes, str]:
        if k != key:
            return real_get(k)
        calls["get"] += 1
        return (f'{{"release": "{state["release"]}"}}'.encode(), str(state["etag"]))

    wrong: list[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        storage.data_etag = etag
        storage.get_data_object = get
        reference.cache_dir = lambda: Path(tmp)
        reference._clock = lambda: now[0]
        try:
            # 1
            check(wrong, "d1452-first-read", (reference.current_release(area), calls["get"]), ("a" * 12, 1))
            # 2
            state.update(release="b" * 12, etag="e2")
            now[0] += 60
            got = (reference.current_release(area), calls["etag"], calls["get"])
            check(wrong, "d1452-within-10-min-asks-nothing", got, ("a" * 12, 1, 1))
            # 3
            now[0] += 541
            got = (reference.current_release(area), calls["etag"], calls["get"])
            check(wrong, "d1452-move-picked-up-after-10-min", got, ("b" * 12, 2, 2))
            # 4
            now[0] += 601
            got = (reference.current_release(area), calls["etag"], calls["get"])
            check(wrong, "d1452-unchanged-etag-no-download", got, ("b" * 12, 3, 2))
            # 5
            state["down"] = True
            now[0] += 601
            check(wrong, "d1452-bucket-down-keeps-release", reference.current_release(area), "b" * 12)
            state["down"] = False
            # 6
            state.update(release="c" * 12, etag="e3")
            now[0] += 1
            before = reference.current_release(area)
            reference.forget(area)
            check(wrong, "d1452-forget-reads-at-once", (before, reference.current_release(area)), ("b" * 12, "c" * 12))
        finally:
            storage.data_etag, storage.get_data_object = real_etag, real_get
            reference.cache_dir, reference._clock = real_cache, real_clock
            reference.forget(area)
    # 7: every area's reader goes through `current_release` (the same code as rows 1-6), and each names the
    # release its pointer names now.
    from app.core import publish

    areas = {
        "equipment": equipment.live(),
        "materials": materials.area.live(),
        "wagecalc": wagecalc.version(),
        "weather": reference.current_release(normals.AREA),
    }
    # A box's pin (D-1450, a release proved before its pointer moves) wins over the pointer.
    pointers = {a: reference._pinned(a) or publish.live(a) for a in areas}
    check(wrong, "d1452-every-area-reads-its-pointer", areas, pointers)

    for w in wrong:
        print(w)
    print(f"pointer re-check (D-1452): 7 rows, {'all right' if not wrong else f'{len(wrong)} wrong'} (a moved pointer "
          f"read after 10 minutes, not before; an unchanged ETag downloads nothing; a bucket down keeps the release; "
          f"forget reads at once; equipment, materials, wagecalc and weather read their pointers)")
    return 1 if wrong else 0


if __name__ == "__main__":
    raise SystemExit(main())
