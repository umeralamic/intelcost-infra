"""D-1456 (roll back an area's pointer to its previous release), a quantity-table row set.
Through `app/features/platform/pointers.py`'s own `roll_back`, in the api container, on a made-up area `_qt1456`
added to the areas it allows: the bucket is a dict in memory (chunks, manifests and the pointer), so no real
pointer is read or moved; the database session is rolled back at the end, so no move row stays.
`./quantity-table.sh` runs it:

    docker compose exec -T api sh -lc "cd /srv && python drives/qt-rollback-d1456.py"

Worked by hand (DECISIONS D-1456):
1. Never published (no pointer): roll back refused, nothing logged.
2. Pointer on release A, nothing before it: roll back refused ("No earlier ... release is recorded").
3. A then B (previous A): roll back puts the pointer on A (previous B), and logs one move B -> A, "roll back".
4. The release it would return to no longer matches its manifest: refused, the pointer stays where it was.
5. wagecalc (manual, D-1448) is not an area roll back offers: refused as not found.
"""

import guard  # noqa: F401  (first: the protected projects refused before any read or write, D-667)

import asyncio
import json


def check(wrong: list[str], rid: str, got: object, want: object) -> None:
    if got != want:
        wrong.append(f"FAIL  {rid}: {got!r}, expected {want!r}")


async def run(wrong: list[str]) -> None:
    from botocore.exceptions import ClientError
    from sqlalchemy import select

    from app.core import publish, reference, storage
    from app.core.errors import ConflictError, NotFoundError
    from app.database import SessionFactory
    from app.features.platform import pointers
    from app.features.platform.models import ReferencePointerMove

    area = "_qt1456"
    bucket: dict[str, bytes] = {}
    real = (storage.get_data_object, storage.put_data_pointer, pointers.ROLLBACK_AREAS)

    def get(k: str) -> tuple[bytes, str]:
        if not k.startswith(f"{area}/"):
            return real[0](k)
        if k not in bucket:
            raise ClientError({"Error": {"Code": "NoSuchKey", "Message": "stood in"}}, "GetObject")
        return bucket[k], f'"{hash(bucket[k])}"'

    def put_pointer(k: str, body: bytes) -> None:
        if not k.startswith(f"{area}/"):
            raise RuntimeError(f"the drive may not move {k}")
        bucket[k] = body

    def release(rows: list[tuple[str, str]]) -> str:
        built = publish.build(area, {"t": (("k", "v"), list(rows))}, "D-1456 QT", "2026-12-04")
        for name, blob in built.chunks.items():
            bucket[reference.chunk_key(area, built.release, name)] = blob
        bucket[reference.manifest_key(area, built.release)] = built.manifest
        return built.release

    async def refused(session: object, a: str) -> str:
        try:
            await pointers.roll_back(session, a, "qt")  # type: ignore[arg-type]
        except NotFoundError:
            return "not found"
        except ConflictError as exc:
            return "conflict: " + str(exc).split(";")[0].split(":")[0]
        return "moved"

    storage.get_data_object = get
    storage.put_data_pointer = put_pointer
    pointers.ROLLBACK_AREAS = (*real[2], area)
    try:
        async with SessionFactory() as s:
            moves = lambda: s.scalars(  # noqa: E731
                select(ReferencePointerMove).where(ReferencePointerMove.area == area)
            )
            a = release([("1", "one")])
            b = release([("1", "two")])
            # 1
            check(wrong, "d1456-never-published-refused", await refused(s, area), "conflict: No earlier _qt1456 release is recorded")
            # 2
            publish.point(area, a, "qt")
            check(wrong, "d1456-no-earlier-refused", await refused(s, area), "conflict: No earlier _qt1456 release is recorded")
            await s.flush()
            check(wrong, "d1456-refusals-log-nothing", len((await moves()).all()), 0)
            # 3
            publish.point(area, b, "qt")
            back = await pointers.roll_back(s, area, "qt")
            await s.flush()
            logged = [(m.old_release, m.new_release, m.detail.get("action")) for m in (await moves()).all()]
            check(wrong, "d1456-roll-back-returns-previous", (back.release, back.previous), (a, b))
            pointer = json.loads(bucket[reference.pointer_key(area)])
            check(wrong, "d1456-pointer-in-bucket", (pointer["release"], pointer["previous"]), (a, b))
            check(wrong, "d1456-move-logged", logged, [(b, a, "roll back")])
            # 4
            bucket[reference.chunk_key(area, b, "t")] += b"x"
            got = await refused(s, area)
            check(wrong, "d1456-unverified-refused", got, f"conflict: The _qt1456 release {b} did not verify")
            check(wrong, "d1456-unverified-pointer-stays", json.loads(bucket[reference.pointer_key(area)])["release"], a)
            # 5
            check(wrong, "d1456-wagecalc-not-offered", await refused(s, "wagecalc"), "not found")
            await s.rollback()
    finally:
        storage.get_data_object, storage.put_data_pointer, pointers.ROLLBACK_AREAS = real


def main() -> int:
    wrong: list[str] = []
    asyncio.run(run(wrong))
    for w in wrong:
        print(w)
    print(f"D-1456 roll back: {9 - len(wrong)}/9 rows right" + ("" if wrong else " (PASS)"))
    return 1 if wrong else 0


if __name__ == "__main__":
    raise SystemExit(main())
