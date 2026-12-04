#!/usr/bin/env bash
# The quantity table's input key (D-1367, D-1373): one hash over the files the QT reads from this repo and the
# enforcement files (the lock and gate helpers, the hooks), so a QT pass can be tied to exactly the files an infra
# commit stages.
#
#   ./qt-key.sh --worktree   the files as they are on disk (tracked and untracked, not ignored): what a QT run reads.
#                            The hooks are read LIVE from E:\Intelcost\.claude\hooks\ (the ones running during the QT)
#                            under their mirror paths workspace/.claude/hooks/<name>.
#   ./qt-key.sh --index      the files as staged: what a commit would record (the hooks as the staged mirror copies)
#   ./qt-key.sh --touches    exit 0 when the staged changes touch one of these files (else 1)
#   ./qt-key.sh --names-touch   exit 0 when a path on stdin is one of these files (D-1381, the infra push gate)
#   ./qt-key.sh --gates      the gates hash (D-1400, the founder's D-1397 10: a gate change voids older pass stamps of
#                            its kind): one hash over gate-commit.sh, gate-push.sh, qt-key.sh and lock.sh as they are
#                            on disk here and the LIVE hooks under their mirror paths (D-1402, the founder: the hooks
#                            and lock.sh count as gate scripts). gate-commit.sh writes it into every app, api, infra
#                            and market stamp as "gates <hash>"; the hook and gate-push.sh count a stamp only when it
#                            equals this. A QT stamp is keyed by name to the QT inputs, which hold these files already.
#
# A QT that exits 0 with 0 FAIL lines writes E:\Intelcost\.private\gate-pass\qt-<key> (its --worktree key, the same
# at its start and its end); the founder gate hook lets an infra commit that touches one of these files through only
# when that stamp exists for the --index key. So a commit of a hook change needs the staged mirror to equal the live
# hooks the QT ran with.

set -u
cd "$(dirname "$0")" || exit 2
# D-1455: migration-proof.sh (the api push's migration proof) is a gate script too.
INPUTS=(quantity-table.sh browser/quantity-table.mjs browser/lib drives lock.sh gate-commit.sh gate-push.sh qt-key.sh migration-proof.sh)
GATES=(gate-commit.sh gate-push.sh qt-key.sh lock.sh migration-proof.sh)
HOOKS_MIRROR=workspace/.claude/hooks
HOOKS_LIVE="${INTELCOST_HOOKS_LIVE:-../.claude/hooks}"
RE='^(quantity-table\.sh|browser/quantity-table\.mjs|browser/lib/|drives/|lock\.sh|gate-commit\.sh|gate-push\.sh|qt-key\.sh|migration-proof\.sh|workspace/\.claude/hooks/)'

case "${1:-}" in
  --worktree)
    # Each file's blob id as `git add` would store it, beside its path.
    # One git process hashes them all (a process per file takes seconds on Windows).
    files=$(git ls-files -co --exclude-standard -- "${INPUTS[@]}" | while IFS= read -r p; do [ -f "$p" ] && echo "$p"; done)
    hooks=$(for p in "$HOOKS_LIVE"/*; do [ -f "$p" ] && echo "$p"; done)
    [ -n "$hooks" ] || { echo "qt-key: no live hooks in $HOOKS_LIVE" >&2; exit 2; }
    {
      paste -d' ' <(printf '%s\n' "$files" | git hash-object --stdin-paths) <(printf '%s\n' "$files")
      paste -d' ' <(printf '%s\n' "$hooks" | git hash-object --stdin-paths) \
        <(printf '%s\n' "$hooks" | while IFS= read -r p; do echo "$HOOKS_MIRROR/${p##*/}"; done)
    } | LC_ALL=C sort -u -k2 | git hash-object --stdin ;;
  --index)
    git ls-files -s -- "${INPUTS[@]}" "$HOOKS_MIRROR" | while read -r _mode blob _stage p; do
      printf '%s %s\n' "$blob" "$p"
    done | LC_ALL=C sort -u -k2 | git hash-object --stdin ;;
  --touches)
    git diff --cached --name-only | grep -Eq "$RE" ;;
  --names-touch)
    # D-1381: exit 0 when one of the repo paths on stdin (one a line) is one of these files (the infra push gate
    # reads the pushed range's names this way).
    grep -Eq "$RE" ;;
  --gates)
    # D-1400: each gate script's blob id beside its name, hashed once. D-1402: lock.sh and the live hooks (under
    # their mirror paths, as --worktree reads them) are gate scripts too. Any missing file, or no live hook, fails
    # (no hash: every stamp counts as void).
    for p in "${GATES[@]}"; do [ -f "$p" ] || { echo "qt-key: no $p" >&2; exit 2; }; done
    hooks=$(for p in "$HOOKS_LIVE"/*; do [ -f "$p" ] && echo "$p"; done)
    [ -n "$hooks" ] || { echo "qt-key: no live hooks in $HOOKS_LIVE" >&2; exit 2; }
    paths=$(printf '%s\n' "${GATES[@]}" "$hooks")
    names=$(printf '%s\n' "${GATES[@]}"; printf '%s\n' "$hooks" | while IFS= read -r p; do echo "$HOOKS_MIRROR/${p##*/}"; done)
    ids=$(printf '%s\n' "$paths" | git hash-object --stdin-paths) || { echo "qt-key: a gate file could not be hashed" >&2; exit 2; }
    [ "$(printf '%s\n' "$ids" | grep -c .)" = "$(printf '%s\n' "$names" | grep -c .)" ] ||
      { echo "qt-key: a gate file could not be hashed" >&2; exit 2; }
    paste -d' ' <(printf '%s\n' "$ids") <(printf '%s\n' "$names") | LC_ALL=C sort -u -k2 | git hash-object --stdin ;;
  *) echo "usage: qt-key.sh --worktree | --index | --touches | --names-touch | --gates"; exit 2 ;;
esac
