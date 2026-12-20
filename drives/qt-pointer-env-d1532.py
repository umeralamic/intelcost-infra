"""D-1532 (each environment reads and moves its own bucket pointer; the bench's fuel refresh paused), a quantity-table
row set. Through the api's own `app/core/storage.py` (`data_pointer_name`, `put_data_pointer`, `put_data_new`),
`app/core/reference.py` (`pointer_key`, `current_release`), `app/core/publish.py` (`point`, `live`),
`app/features/platform/attention.py` (`log_move`) and `app/worker/tasks/fuel.py`, in the api container, on a made-up
area `_qt1532` held in a dict in memory (the data bucket's client stood in): nothing reaches the bucket.
`./quantity-table.sh` runs it:

    docker compose exec -T api sh -lc "cd /srv && python drives/qt-pointer-env-d1532.py"

Worked by hand (DECISIONS D-1532):

1. The pointer names: unset `current.json`; `staging` `current.staging.json`.
2. Unset: the key read and moved is `_qt1532/current.json`, as before D-1532.
3. Staging, only the shared pointer (R0) in the bucket: it reads R0, from `current.json`.
4. The bench moves to R1: `_qt1532/current.bench.json` is written, naming R1 with previous R0; `current.json` is
   unchanged, byte for byte.
5. The bench reads R1; staging, past its 10 minutes, still reads R0.
6. Staging moves to R2: `current.staging.json` names R2 (previous R0); staging past 10 minutes reads R2, the bench
   R1, unset R0. Three pointers, one bucket.
7. An unreachable bucket is not a missing pointer: staging, holding R2, keeps R2 when its own pointer cannot be read
   (it does not fall back to `current.json`).
8. Refused: the bench writing `current.json` or `current.staging.json`; staging writing `current.bench.json`; unset
   writing `current.bench.json`. Allowed: unset writing `current.json`.
9. `put_data_new` refuses `current.json` and `current.bench.json`.
10. A logged move names the pointer it moved (`detail.pointer`).
11. `FUEL_REFRESH_ENABLED=false`: the refresh and the catch-up return "paused" before any EIA call.
"""

import guard  # noqa: F401  (first: the protected projects refused before any read or write, D-667)

import json
import tempfile
from pathlib import Path
from types import SimpleNamespace


def check(wrong: list[str], rid: str, got: object, want: object) -> None:
    if got != want:
        wrong.append(f"FAIL  {rid}: {got!r}, expected {want!r}")


def main() -> int:
    from botocore.exceptions import ClientError

    from app.config import settings
    from app.core import publish, reference, storage
    from app.features.platform import attention
    from app.worker.tasks import fuel

    area = "_qt1532"
    bucket: dict[str, bytes] = {}
    down: set[str] = set()
    now = [2_000_000.0]

    class Client:
        def _missing(self, key: str, op: str) -> ClientError:
            if key in down:
                return ClientError({"Error": {"Code": "503", "Message": "stood in"}}, op)
            return ClientError({"Error": {"Code": "404" if op == "HeadObject" else "NoSuchKey"}}, op)

        def head_object(self, Bucket: str, Key: str) -> dict:  # noqa: N803
            if not Key.startswith(f"{area}/"):
                raise RuntimeError(f"the drive may not read {Key}")
            if Key in down or Key not in bucket:
                raise self._missing(Key, "HeadObject")
            return {"ETag": f'"{hash(bucket[Key])}"'}

        def get_object(self, Bucket: str, Key: str) -> dict:  # noqa: N803
            if not Key.startswith(f"{area}/"):
                raise RuntimeError(f"the drive may not read {Key}")
            if Key in down or Key not in bucket:
                raise self._missing(Key, "GetObject")
            return {"Body": SimpleNamespace(read=lambda: bucket[Key]), "ETag": f'"{hash(bucket[Key])}"'}

        def put_object(self, Bucket: str, Key: str, Body: bytes, **_: object) -> dict:  # noqa: N803
            if not Key.startswith(f"{area}/"):
                raise RuntimeError(f"the drive may not write {Key}")
            if _.get("IfNoneMatch") == "*" and Key in bucket:
                raise ClientError({"Error": {"Code": "PreconditionFailed"}}, "PutObject")
            bucket[Key] = Body
            return {}

    def release(note: str) -> str:
        built = publish.build(area, {"t": (("k", "v"), [("1", note)])}, "D-1532 QT", "2026-12-20")
        for name, blob in built.chunks.items():
            bucket[reference.chunk_key(area, built.release, name)] = blob
        bucket[reference.manifest_key(area, built.release)] = built.manifest
        return built.release

    def as_env(env: str) -> None:
        settings.data_pointer_env = env

    def reads(env: str) -> str:
        as_env(env)
        reference.forget(area)
        return reference.current_release(area)

    def refused(env: str, key: str, new: bool = False) -> bool:
        as_env(env)
        try:
            if new:
                storage.put_data_new(key, b"{}", "application/json")
            else:
                storage.put_data_pointer(key, b"{}")
        except ValueError:
            return True
        return False

    real = (
        storage._data_client,
        reference.cache_dir,
        reference._clock,
        settings.data_pointer_env,
        settings.fuel_refresh_enabled,
    )
    wrong: list[str] = []
    rows = 0
    with tempfile.TemporaryDirectory() as tmp:
        storage._data_client = lambda: Client()  # type: ignore[assignment]
        reference.cache_dir = lambda: Path(tmp)
        reference._clock = lambda: now[0]
        try:
            shared = f"{area}/current.json"
            r0, r1, r2 = release("zero"), release("one"), release("two")
            bucket[shared] = json.dumps({"release": r0, "previous": None}).encode()
            shared_bytes = bucket[shared]
            # 1
            check(wrong, "d1532-names", (storage.data_pointer_name(""), storage.data_pointer_name("staging")),
                  ("current.json", "current.staging.json"))
            # 2
            as_env("")
            check(wrong, "d1532-unset-is-shared", reference.pointer_key(area), shared)
            # 3
            check(wrong, "d1532-staging-falls-back", (reads("staging"), reference._pointer_bytes(area)[0]), (r0, shared))
            # 4
            as_env("bench")
            publish.point(area, r1, "D-1532 QT bench")
            body = json.loads(bucket.get(f"{area}/current.bench.json", b"{}"))
            check(wrong, "d1532-bench-move-own-key", (body.get("release"), body.get("previous")), (r1, r0))
            check(wrong, "d1532-bench-move-shared-unchanged", bucket[shared] == shared_bytes, True)
            # 5
            check(wrong, "d1532-bench-reads-own", reads("bench"), r1)
            as_env("staging")
            reference.current_release(area)
            now[0] += reference.POINTER_TTL + 1
            check(wrong, "d1532-staging-unmoved-after-recheck", reference.current_release(area), r0)
            # 6
            publish.point(area, r2, "D-1532 QT staging")
            body = json.loads(bucket[f"{area}/current.staging.json"])
            now[0] += reference.POINTER_TTL + 1
            check(wrong, "d1532-staging-own-after-recheck", (reference.current_release(area), body["previous"]), (r2, r0))
            check(wrong, "d1532-three-pointers", (reads("bench"), reads("staging"), reads("")), (r1, r2, r0))
            # 7
            as_env("staging")
            reference.current_release(area)
            down.add(f"{area}/current.staging.json")
            now[0] += reference.POINTER_TTL + 1
            check(wrong, "d1532-unreachable-is-not-missing", reference.current_release(area), r2)
            down.clear()
            # 8
            check(wrong, "d1532-refusals",
                  (refused("bench", shared), refused("bench", f"{area}/current.staging.json"),
                   refused("staging", f"{area}/current.bench.json"), refused("", f"{area}/current.bench.json"),
                   refused("", shared)),
                  (True, True, True, True, False))
            bucket[shared] = shared_bytes
            # 9
            check(wrong, "d1532-new-refuses-pointers",
                  (refused("", shared, new=True), refused("bench", f"{area}/current.bench.json", new=True)),
                  (True, True))
            # 10
            as_env("bench")
            added: list[object] = []
            row = attention.log_move(SimpleNamespace(add=added.append), area, r0, r1, "qt", {"week": "x"})  # type: ignore[arg-type]
            check(wrong, "d1532-move-names-pointer", (row.detail, len(added)),
                  ({"week": "x", "pointer": f"{area}/current.bench.json"}, 1))
            # 11
            settings.fuel_refresh_enabled = False
            check(wrong, "d1532-fuel-paused", (fuel.refresh_fuel_prices(), fuel.catch_up_fuel_prices()),
                  ({"skipped": "paused"}, {"skipped": "paused"}))
            rows = 11
        finally:
            storage._data_client = real[0]  # type: ignore[assignment]
            reference.cache_dir, reference._clock = real[1], real[2]
            settings.data_pointer_env, settings.fuel_refresh_enabled = real[3], real[4]
            reference.forget(area)
    for line in wrong:
        print(line)
    if wrong or rows == 0:
        print(f"pointers per environment (D-1532): {len(wrong)} wrong of {rows} rows")
        return 1
    print(f"pointers per environment (D-1532): {rows} rows right (names; unset as before; fallback to current.json;"
          " a bench move writes only its own and staging does not see it, a staging move the same; an unreachable"
          " bucket kept, not a fallback; the refusals; a logged move names its pointer; the fuel refresh paused)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
