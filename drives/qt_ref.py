"""F49 run 5 (D-1458): the quantity table's expected answers read the bucket, not the dropped schemas.

The equipment and material libraries' live releases (each area's `current.json`, or the box's pin) are
loaded into session temporary tables named `eqlib_<table>` and `matlib_<table>`: the columns as the
release's `_columns` chunk types them (without the rank columns), the rows in the stored order. The
QT's SQL reads them as it read `eqlib.<table>` and `matlib.<table>`. A temporary table lives as long as
its connection, so each connection loads what it reads. Nothing is written outside the session.

    with sync_engine.connect() as conn:
        qt_ref.load(conn, "eqlib_eq_class", "matlib_mat_default")
    async with SessionFactory() as session:
        await qt_ref.load_async(session, "eqlib_eq_setting")

`./quantity-table.sh` runs `python drives/qt_ref.py -` (the SQL on stdin, so no shell or path
conversion touches it) for its own psql reads: the tables the
query names, loaded, then the query, printed as `psql -At` prints it.
"""

import guard  # noqa: F401  (first: the protected projects refused before any read or write, D-667)

import sys
from typing import Any

PG = {
    "i": "bigint",
    "n": "numeric",
    "b": "boolean",
    "d": "date",
    "t": "timestamptz",
    "j": "jsonb",
    "a": "text[]",
    "s": "text",
}


def _libraries() -> dict[str, tuple[Any, ...]]:
    """prefix -> (area, ranks of a table, its records, the types of a release, tables, live)."""
    from app.features.equipment import library as equipment
    from app.features.materials import library as materials

    def eq_types(release: str) -> dict[str, dict[str, str]]:
        return equipment._types(release)

    return {
        "eqlib": (
            "equipment",
            lambda t: equipment.TABLES[t].ranks,
            equipment._as_records,
            eq_types,
            equipment.TABLES,
            equipment.live,
        ),
        "matlib": (
            "materials",
            lambda t: materials.area.tables[t].ranks,
            materials.area.records,
            materials.area.types,
            materials.area.tables,
            materials.area.live,
        ),
    }


def statements(*names: str) -> list[tuple[str, str, str, list[dict[str, Any]]]]:
    """For each `eqlib_<table>` / `matlib_<table>`: its CREATE, its INSERT and its rows (stored text)."""
    libs = _libraries()
    out = []
    releases: dict[str, str] = {}
    for name in names:
        prefix, _, table = name.partition("_")
        if prefix not in libs:
            raise SystemExit(f"qt_ref: {name} is not an eqlib_ or matlib_ table")
        _area, ranks, records, types, tables, live = libs[prefix]
        if table not in tables:
            raise SystemExit(f"qt_ref: {prefix} has no table {table}")
        release = releases.setdefault(prefix, live())
        tags = types(release)[table]
        columns, rows = records(table, release)
        keep = [i for i, c in enumerate(columns) if c not in ranks(table)]
        cols = [columns[i] for i in keep]
        create = f"CREATE TEMPORARY TABLE IF NOT EXISTS {name} (" + ", ".join(
            f'"{c}" {PG[tags[c]]}' for c in cols
        ) + ")"
        values = []
        for i, c in enumerate(cols):
            p = f"CAST(:p{i} AS text)"
            if tags[c] == "a":
                values.append(
                    f"CASE WHEN {p} IS NULL THEN NULL ELSE ARRAY(SELECT jsonb_array_elements_text(CAST({p} AS jsonb))) END"
                )
            else:
                values.append(f"CAST({p} AS {PG[tags[c]]})")
        insert = f"INSERT INTO {name} (" + ", ".join(f'"{c}"' for c in cols) + ") VALUES (" + ", ".join(values) + ")"
        params = [{f"p{j}": r[i] for j, i in enumerate(keep)} for r in rows]
        out.append((name, create, insert, params))
    return out


def load(conn: Any, *names: str) -> None:
    """The tables, as session temporary tables on a sync connection (times read in UTC)."""
    from sqlalchemy import text

    conn.execute(text("SET TIME ZONE 'UTC'"))
    for name, create, insert, params in statements(*names):
        conn.execute(text(f"DROP TABLE IF EXISTS pg_temp.{name}"))
        conn.execute(text(create))
        if params:
            conn.execute(text(insert), params)


async def load_async(session: Any, *names: str) -> None:
    """The same on an async session."""
    from sqlalchemy import text

    await session.execute(text("SET TIME ZONE 'UTC'"))
    for name, create, insert, params in statements(*names):
        await session.execute(text(f"DROP TABLE IF EXISTS pg_temp.{name}"))
        await session.execute(text(create))
        if params:
            await session.execute(text(insert), params)


def _psql(v: Any) -> str:
    """A value as `psql -At` prints it (a JSON value is cast to text in the query itself)."""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "t" if v else "f"
    return str(v)


def main() -> int:
    import re

    from sqlalchemy import text

    from app.database import sync_engine

    query = sys.stdin.read() if sys.argv[1:] == ["-"] else sys.argv[1]
    names = sorted(set(re.findall(r"\b(?:eqlib|matlib)_[a-z_]+\b", query)))
    with sync_engine.connect() as conn:
        load(conn, *names)
        for row in conn.execute(text(query)):
            print("|".join(_psql(v) for v in row))
        conn.rollback()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
