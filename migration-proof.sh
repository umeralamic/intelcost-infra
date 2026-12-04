#!/usr/bin/env bash
# The api migration proof (D-1455, the founder: "an api push is refused unless (a) origin/staging was merged into the
# pushed tree and (b) a migration proof stamp (empty scratch database -> schema equals the bench, alembic check clean)
# exists for that exact tree"). The api repo's CLAUDE.md, "Migrations: one file per push", steps 1, 4 and 5.
#
#   ./migration-proof.sh --owner D-NNNN
#
#   1. Refuses unless the api repo is on umer-dev and clean (the bench api's /srv/app and /srv/alembic are bind mounts
#      of the working tree, so a clean tree is HEAD's tree), and no quantity table runs.
#   2. `git fetch origin staging`; refuses unless origin/staging is an ancestor of HEAD (merged).
#   3. After its own founder-active quiet (hard rule 12; the stamp is spent at once), in the bench: a new empty
#      database scratch_mp_<epoch>; one exec into the api container migrates it to head, runs `alembic check` and
#      `alembic heads` (exactly one) and reads the bench's own revision (it must be that head); `pg_dump
#      --schema-only` of the scratch and the bench, normalised (comments, \restrict, blank lines, and the two
#      renderings Postgres gives one IN check), compared line by line. The scratch database is dropped on every exit.
#   4. Every exit code 0 and 0 lines differ: writes E:\Intelcost\.private\gate-pass\migproof-<HEAD's tree> with the
#      staging commit and "gates <qt-key.sh --gates>". gate-push.sh api and the founder gate hook refuse an api push
#      without it (24 h, by the current gate scripts, D-1400).
#
# Nothing in the bench's own database is written. The diff is kept in the report folder when it is not empty.

set -u
set -o pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/.." && pwd)"
PASS_DIR="${INTELCOST_GATE_PASS:-$root/.private/gate-pass}"
repo="$root/intelcost-app-fastapi"

die() { echo "migration-proof: REFUSED: $*" >&2; exit 1; }

owner=''
while [ $# -gt 0 ]; do
  case "$1" in
    --owner) owner="${2:-}"; shift 2 ;;
    *) die "unknown argument '$1' (only --owner D-NNNN)" ;;
  esac
done
[ -n "$owner" ] || die "--owner D-NNNN is required"

cd "$repo" || die "no api repo at $repo"
[ "$(git branch --show-current)" = "umer-dev" ] || die "the api repo is not on umer-dev"
git diff --cached --quiet || die "changes are staged in the api repo"
[ -z "$(git diff --name-only)" ] || die "unstaged changes in the api repo"
[ -z "$(git ls-files --others --exclude-standard)" ] || die "untracked files in the api repo (not ignored)"
head="$(git rev-parse HEAD)"
tree="$(git rev-parse 'HEAD^{tree}')"
qt="$(bash "$here/lock.sh" qt-running)" && die "$qt; wait for it to finish (./lock.sh status)"

# (a) staging merged.
git fetch -q origin staging || die "git fetch origin staging failed"
staging="$(git rev-parse -q --verify 'refs/remotes/origin/staging^{commit}')" || die "no origin/staging after the fetch"
git merge-base --is-ancestor "$staging" "$head" ||
  die "origin/staging (${staging:0:12}) is not merged into HEAD ${head:0:12}: git merge origin/staging (stop and show the founder on an alembic/ conflict), then run this again"
gates_hash="$(bash "$here/qt-key.sh" --gates)" || die "qt-key.sh --gates failed"
start="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

# (b) the proof, after a quiet.
( cd "$here" && INTELCOST_GUARD_LIST="${INTELCOST_GUARD_LIST:-$root/.private/guard-list.json}" ./founder-active.sh ) ||
  die "founder-active did not answer quiet: no exec into the api container; wait and run it again"
rm -f "$root/.private/founder-quiet.stamp"

db="scratch_mp_$(date -u +%s)"
pg() { (cd "$here" && docker compose exec -T postgres sh -c "$1"); }
cleanup() { pg "psql -U \"\$POSTGRES_USER\" -d postgres -q -c 'DROP DATABASE IF EXISTS $db'" >/dev/null 2>&1; }
trap cleanup EXIT
pg "psql -U \"\$POSTGRES_USER\" -d postgres -q -c 'CREATE DATABASE $db'" || die "could not create $db"

out="$(cd "$here" && docker compose exec -T -e MP_DB="$db" api sh -c 'cd /srv
u="${DATABASE_URL%/*}/$MP_DB"
DATABASE_URL="$u" alembic upgrade head; a=$?
DATABASE_URL="$u" alembic check; b=$?
h=$(alembic heads 2>&1); c=$?
printf "%s\n" "$h"
n=$(printf "%s\n" "$h" | grep -c "(head)")
hd=$(printf "%s\n" "$h" | grep "(head)" | cut -d" " -f1)
cur=$(alembic current 2>/dev/null | grep -o "^[0-9a-f]*" | head -1)
echo "bench at ${cur:-?}, head ${hd:-?}"
[ -n "$hd" ] && [ "$cur" = "$hd" ]; d=$?
echo "MP upgrade=$a check=$b heads_exit=$c bench_at_head=$d heads=$n"' 2>&1)"
rc=$?
printf '%s\n' "$out"
[ "$rc" -eq 0 ] || die "the exec into the api container exited $rc"
line="$(printf '%s\n' "$out" | grep '^MP ' | tail -1)"
[ -n "$line" ] || die "the container printed no exit codes"
for kv in ${line#MP }; do
  k="${kv%%=*}"
  v="${kv#*=}"
  case "$k" in
    heads) [ "$v" = 1 ] || die "alembic heads shows $v heads, not exactly one" ;;
    bench_at_head) [ "$v" = 0 ] || die "the bench database is not at the tree's head: migrate the bench first (hard rule 12), then run this again" ;;
    *) [ "$v" = 0 ] || die "$k exited $v: no proof stamp" ;;
  esac
done

norm() {
  grep -v -e '^--' -e '^\\restrict ' -e '^\\unrestrict ' -e '^[[:space:]]*$' |
    sed -E -e "s/\\('([^']*)'::character varying\\)::text/'\\1'/g" \
      -e "s/'([^']*)'::character varying/'\\1'/g" \
      -e 's/\(ARRAY\[([^]]*)\]\)::text\[\]/ARRAY[\1]/g'
}
tmp="$(mktemp -d)"
pg "pg_dump -U \"\$POSTGRES_USER\" --schema-only --no-owner -d $db" | norm >"$tmp/scratch.sql" || die "pg_dump of $db failed"
pg "pg_dump -U \"\$POSTGRES_USER\" --schema-only --no-owner -d \"\$POSTGRES_DB\"" | norm >"$tmp/bench.sql" || die "pg_dump of the bench failed"
[ -s "$tmp/scratch.sql" ] && [ -s "$tmp/bench.sql" ] || die "an empty schema dump"
diff "$tmp/bench.sql" "$tmp/scratch.sql" >"$tmp/diff.txt"
dl="$(grep -c '^[<>]' "$tmp/diff.txt")"
if [ "$dl" != 0 ]; then
  keep="$here/morning-report-$(date -u +%Y-%m-%d)/migration-proof-${tree:0:12}.diff"
  mkdir -p "$(dirname "$keep")" && cp "$tmp/diff.txt" "$keep"
  head -40 "$tmp/diff.txt"
  rm -rf "$tmp"
  die "the scratch schema differs from the bench in $dl lines (kept in $keep)"
fi
sl="$(grep -c . "$tmp/scratch.sql")"
rm -rf "$tmp"

[ "$(git rev-parse HEAD)" = "$head" ] || die "HEAD moved during the proof"
[ -z "$(git diff --name-only)$(git ls-files --others --exclude-standard)" ] || die "the working tree changed during the proof"
[ "$(bash "$here/qt-key.sh" --gates)" = "$gates_hash" ] || die "a gate script changed during the proof: no stamp"
mkdir -p "$PASS_DIR"
printf 'migration proof api tree %s head %s staging %s, %s to %s, owner %s: %s, schema %s lines, 0 differ, scratch %s dropped\ngates %s\n' \
  "$tree" "$head" "$staging" "$start" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$owner" "${line#MP }" "$sl" "$db" "$gates_hash" \
  >"$PASS_DIR/migproof-$tree"
echo "migration-proof: staging ${staging:0:12} merged; ${line#MP }; schema $sl lines, 0 differ; stamp migproof-${tree:0:12}"
