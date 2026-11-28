"""Bench only: end one throwaway's 30-day deletion grace now and erase it (D-1407, D-1415), for a smoke.

    docker compose exec -T api sh -lc "cd /srv && python drives/expire-grace.py --workspace <uuid> [--fail-files]"
    docker compose exec -T api sh -lc "cd /srv && python drives/expire-grace.py --account <email> [--fail-files]"
    docker compose exec -T api sh -lc "cd /srv && python drives/expire-grace.py --day40 <subject uuid> [--fail-files]"
    docker compose exec -T api sh -lc "cd /srv && python drives/expire-grace.py --retry <subject uuid>"

Never an api route: the grace ends early only here, on the local bench, for a throwaway. Refused, before
anything is read: ENVIRONMENT not local; any id or address on the guard list (founder workspaces and
accounts, protected and test projects, kept workspaces, the test copy, the seeded account; the guard
module refuses a founder id on the command line at import as well); a workspace whose name, or an
account whose address, does not start with `fx.`; a subject not deleted. Then it sets that subject's
`erase_after` (and for an account, its own deleted workspaces') to now and runs the erasure for that
subject alone: references and files first, rows after, its deletion record kept.

`--fail-files` (D-1415): in this process only, every file delete under the subject fails (as if the bucket
refused it), so the day-30 erasure keeps bare file references while the rows go.
`--day40 <subject>`: an erased throwaway's record with references left is moved to day 40 (its erase date
10 days and a second back) and the nightly retry run for it alone: the admins' alert fires once. The alert's
in-app notifications and emails are captured and rolled back (counted, never sent: a platform admin can be a
founder account); the worker's error line is printed. `--retry <subject>`: the nightly retry for it alone, for
real (no failure): its references cleared. Both take only a record erased in the last 24 hours whose subject
is not on the guard list (the subject's row is gone, so its name cannot be read any more).
Prints the record: ids, counts and references (keys cut after their last uuid, no names), never a name or address.
"""

import guard  # noqa: F401  (first: the protected projects refused before any read or write, D-667)

import logging
import sys
import uuid as uuid_module
from datetime import UTC, datetime, timedelta

from guard_list import _DATA, FOUNDER_EMAILS, FOUNDER_OWNER, FOUNDER_WORKSPACES, KEEP_WORKSPACES  # noqa: E402
from guard_list import PROTECTED_PROJECTS, SEEDED_EMAIL, TEST_COPY  # noqa: E402

REFUSED_IDS = {
    *FOUNDER_WORKSPACES,
    *KEEP_WORKSPACES,
    *PROTECTED_PROJECTS,
    *(k.lower() for k in _DATA.get("test_projects", {})),
    TEST_COPY,
}
REFUSED_EMAILS = {*FOUNDER_EMAILS, FOUNDER_OWNER, SEEDED_EMAIL}
MODES = ("--workspace", "--account", "--day40", "--retry")


def refuse(why: str) -> int:
    print(f"expire-grace: refused, {why}", file=sys.stderr)
    return 1


def main(argv: list[str]) -> int:
    fail_files = "--fail-files" in argv
    args = [a for a in argv if a != "--fail-files"]
    if len(args) != 2 or args[0] not in MODES or (fail_files and args[0] == "--retry"):
        return refuse("usage: --workspace <uuid> | --account <email> | --day40 <uuid> [--fail-files] | --retry <uuid>")
    kind, value = args[0], args[1].strip().lower()
    if value in REFUSED_IDS or value in REFUSED_EMAILS:
        return refuse("that id or address is on the guard list")

    from sqlalchemy import select, update

    import app.models_registry  # noqa: F401
    from app.config import settings
    from app.core import storage
    from app.database import SyncSessionFactory
    from app.features.auth.models import User
    from app.features.deletion import erase
    from app.features.deletion.models import DeletionRecord
    from app.features.workspace.models import Workspace

    if str(getattr(settings, "environment", "")).lower() != "local":
        return refuse("this is not the local bench")
    now = datetime.now(UTC)
    with SyncSessionFactory() as session:
        if kind in ("--day40", "--retry"):
            try:
                subject = uuid_module.UUID(value)
            except ValueError:
                return refuse("not a uuid")
            record = session.scalar(
                select(DeletionRecord).where(DeletionRecord.subject_uuid == subject).order_by(DeletionRecord.id.desc()).limit(1)
            )
            if record is None or record.erased_at is None or record.erased_at < now - timedelta(hours=24):
                return refuse("no record of that subject erased in the last 24 hours")
            if not record.file_refs:
                return refuse("that record has no file references left")
        elif kind == "--workspace":
            workspace = session.scalar(select(Workspace).where(Workspace.uuid == uuid_module.UUID(value)))
            if workspace is None or not workspace.name.startswith("fx."):
                return refuse("no throwaway workspace (named fx.) with that id")
            owner = session.scalar(select(User.email).where(User.id == workspace.owner_id)) or ""
            if owner.lower() in REFUSED_EMAILS or str(workspace.uuid) in REFUSED_IDS:
                return refuse("its owner is on the guard list")
            if workspace.deleted_at is None:
                return refuse("that workspace is not deleted")
            subject = workspace.uuid
            workspace.erase_after = now - timedelta(seconds=1)
        else:
            user = session.scalar(select(User).where(User.email == value))
            if user is None or not value.startswith("fx."):
                return refuse("no throwaway account (fx.) with that address")
            if user.deleted_at is None:
                return refuse("that account is not deleted")
            owned = session.scalars(select(Workspace).where(Workspace.owner_id == user.id)).all()
            if any(str(w.uuid) in REFUSED_IDS or not w.name.startswith("fx.") for w in owned):
                return refuse("it owns a workspace that is not a throwaway")
            subject = user.uuid
            user.erase_after = now - timedelta(seconds=1)
            session.execute(
                update(Workspace)
                .where(Workspace.owner_id == user.id, Workspace.deleted_at.is_not(None))
                .values(erase_after=now - timedelta(seconds=1))
            )

        if fail_files:
            # The subject and, for an account, its own workspaces (erased in the same pass).
            ours = {str(subject)}
            if kind == "--account":
                ours |= {str(w.uuid) for w in owned}

            def refused(prefix: str, **_: object) -> int:
                if not any(u in prefix for u in ours):
                    raise AssertionError("a delete outside the subject")  # never reached: the erasure is scoped
                raise OSError("injected on the bench: the bucket refused the delete")

            storage.delete_prefix = refused  # type: ignore[assignment]
            logging.getLogger("app.features.deletion.erase").setLevel(logging.ERROR)

        if kind == "--day40":
            told: list[str] = []
            erase.mail.queue = lambda *a, **k: told.append("email")  # type: ignore[assignment,attr-defined]
            erase.outbox.commit_and_drain = lambda sess: sess.flush()  # type: ignore[assignment,attr-defined]
            record.erase_after = now - erase.ALERT_AFTER - timedelta(seconds=1)
            session.flush()
            counts = erase.retry_files(session, now, only=subject)
            from app.features.notification.models import Notification

            notes = session.scalar(
                select(__import__("sqlalchemy").func.count()).select_from(Notification).where(
                    Notification.kind == "storage.purge_stuck", Notification.created_at >= now
                )
            )
            alerted_at = record.retry_alerted_at
            refs = list(record.file_refs)
            session.rollback()  # the alert's notifications, the date moved and the counts: nothing kept
            print(f"expire-grace: day 40 for {subject}: {counts}; told {notes} admin(s) in the app and {len(told)} by email "
                  f"(captured, rolled back); alert time {alerted_at:%Y-%m-%d %H:%M:%S} UTC" if alerted_at else
                  f"expire-grace: day 40 for {subject}: {counts}; no alert")
            print(f"references left: {len(refs)}: " + ", ".join(f"{r['key']} ({r['size']} bytes)" for r in refs))
            return 0
        if kind == "--retry":
            counts = erase.retry_files(session, now, only=subject)
            print(f"expire-grace: retry for {subject}: {counts}")
        else:
            session.commit()
            counts = erase.erase_due(session, now, only=subject)
            print(f"expire-grace: erased {counts}")
        record = session.scalar(
            select(DeletionRecord).where(DeletionRecord.subject_uuid == subject).order_by(DeletionRecord.id.desc()).limit(1)
        )
        if record is not None:
            print(
                f"record {record.uuid}: kind {record.kind}, subject {record.subject_uuid}, erased {record.erased_at:%Y-%m-%d %H:%M:%S} UTC, "
                f"outcome {record.outcome}, files deleted {record.files_deleted}, references left {len(record.file_refs)}"
                + (": " + ", ".join(f"{r['key']} ({r['size']} bytes)" for r in record.file_refs) if record.file_refs else "")
            )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
