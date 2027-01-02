#!/usr/bin/env bash
# The one way api source changes (D-1521, the founder's 2026-12-19 follow-up 3; the api's twin of app-apply.sh, D-1507):
# prepared in a stage folder, checked in a scratch copy of the api, then copied into the api in one step, so the bench api
# and its workers never reload onto a half-saved change (a file saved before the helper it imports, 2026-12-19
# 00:17:50-00:19:55 UTC).
#
#   ./api-apply.sh check <stage>   copy the api's working tree (git's tracked and untracked, not ignored) and its mypy
#                                  cache, lay the stage over it, and stream that into a throwaway container of the bench
#                                  api image (no network, removed after; the same packages the running api uses). There:
#                                  ruff check ., ruff format --check ., mypy app, alembic heads (exactly one), and the
#                                  import check: `import main`, `app.worker.celery_app` and every module in its Celery
#                                  include list, with the bench api's own environment; where the api has the AI apps
#                                  feature (F58), its contract gate (`python -m app.features.agent.contract --check`,
#                                  D-1550: a breaking change to the MCP tools needs a major version). All pass: a pass is recorded for
#                                  exactly these staged files over exactly the api as it is. Never writes into the api.
#                                  The container is a run of a bench image (hard rule 12, D-1279 Q27), so the check takes
#                                  its own founder-active quiet first, as gate-commit.sh does, and spends it.
#   ./api-apply.sh apply <stage>   only with a pass (at most 30 min old) for exactly these staged files over exactly the
#                                  api as it is now: copy every staged file into the api in one step, delete the `.remove`
#                                  paths, print the UTC time (the api and workers reload), then wait for the api to answer
#                                  again (GET /docs 200, up to 120 s) and print when it did. The founder-gate hook gates
#                                  this call as a save (a fresh quiet or the founder's grant, no QT on the app lock).
#
# The stage holds files at their api-relative paths (stage/app/core/x.py lands on intelcost-app-fastapi/app/core/x.py),
# and optionally `.remove`, one api-relative path a line, for files to delete. Only api source is accepted: app/,
# main.py, alembic/. An editor or shell save straight into those paths is refused by the hook (D-1521), whatever the quiet
# stamp or the founder's override says. A migration still runs on the bench before the code that needs it (D-1252):
# apply the migration file alone first, run it, then apply the code.
#
# Exit 0: checked (check) or copied (apply; a slow answer afterwards is printed, not an error). Exit 1: refused or failed;
# nothing was written into the api.

set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/.." && pwd)
api="$root/intelcost-app-fastapi"
pass="$root/.private/api-apply"
image=intelcost-bench-api:latest
container=intelcost-bench-api-1
max_age=1800

die() {
  printf 'api-apply: %s\n' "$*" >&2
  exit 1
}

mode=${1:-}
stage=${2:-}
[ "$mode" = check ] || [ "$mode" = apply ] || die "usage: ./api-apply.sh check|apply <stage folder>"
[ -n "$stage" ] && [ -d "$stage" ] || die "no stage folder: ${stage:-(none given)}"
stage=$(cd "$stage" && pwd)
case "$stage/" in "$api"/*) die "the stage folder must be outside the api repo ($stage)" ;; esac

files=()
while IFS= read -r f; do files+=("$f"); done < <(cd "$stage" && find . -type f ! -path ./.remove ! -name '*.pyc' ! -path '*/__pycache__/*' | sed 's|^\./||' | LC_ALL=C sort)
removes=()
if [ -f "$stage/.remove" ]; then
  while IFS= read -r f; do
    f=$(printf '%s' "$f" | tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')
    [ -n "$f" ] && removes+=("$f")
  done <"$stage/.remove"
fi
[ ${#files[@]} -gt 0 ] || [ ${#removes[@]} -gt 0 ] || die "nothing staged in $stage"

allowed='^(app/|main\.py$|alembic/)'
for f in ${files[@]+"${files[@]}"} ${removes[@]+"${removes[@]}"}; do
  case "$f" in /* | *..* | *\\*) die "not an api-relative path: $f" ;; esac
  printf '%s' "$f" | grep -Eq "$allowed" || die "not api source (app/, main.py, alembic/): $f"
done
for f in ${removes[@]+"${removes[@]}"}; do
  [ -e "$stage/$f" ] && die "staged and listed in .remove at once: $f"
done

# The key of a pass: the staged files' paths and contents, the removals, and every file of the api's working tree.
key_now() {
  {
    for f in ${files[@]+"${files[@]}"}; do printf 'S %s %s\n' "$f" "$(sha256sum <"$stage/$f" | cut -d' ' -f1)"; done
    for f in ${removes[@]+"${removes[@]}"}; do printf 'R %s\n' "$f"; done
    (cd "$api" && git ls-files -co --exclude-standard -z | xargs -0 sha256sum 2>/dev/null)
  } | sha256sum | cut -c1-20
}

if [ "$mode" = check ]; then
  key=$(key_now)
  scratch=$(mktemp -d "${TMPDIR:-/tmp}/api-apply.XXXXXX") || die "no scratch folder"
  trap 'rm -rf "${scratch:?}"' EXIT
  (cd "$api" && git ls-files -co --exclude-standard -z | tar --null --ignore-failed-read -T - -cf - 2>/dev/null) | tar -xf - -C "$scratch" ||
    die "could not copy the api's working tree to $scratch"
  [ -f "$scratch/pyproject.toml" ] || die "the scratch copy has no pyproject.toml"
  # mypy's cache only makes the check faster: mypy compares each file with its entry by content and checks again what
  # differs. It is kept in a volume of this script's own (the copy on the host is never written by the container, so it
  # was always cold), named by the image, so another Python, mypy or package set starts an empty one.
  cache_volume="intelcost-api-apply-mypy-$(docker image inspect "$image" --format '{{.Id}}' 2>/dev/null | cut -d: -f2 | cut -c1-12)"
  for f in ${removes[@]+"${removes[@]}"}; do rm -f "${scratch:?}/${f:?}"; done
  (cd "$stage" && tar --exclude=./.remove -cf - .) | tar -xf - -C "$scratch" || die "could not lay the stage over the scratch copy"
  docker image inspect "$image" >/dev/null 2>&1 || die "no local image $image"

  # The bench api's own environment (its env_file and compose environment), for the import check: only what the
  # container sets beyond its image, passed by name so no value is on a command line or on disk.
  image_env=$(docker image inspect "$image" --format '{{range .Config.Env}}{{println .}}{{end}}') || die "cannot read $image"
  live_env=$(docker inspect "$container" --format '{{range .Config.Env}}{{println .}}{{end}}') || die "cannot read $container's environment (is the bench api up?)"

  # A run of a bench image (hard rule 12): its own quiet first, spent at once (as gate-commit.sh does).
  (cd "$here" && INTELCOST_GUARD_LIST="${INTELCOST_GUARD_LIST:-$root/.private/guard-list.json}" ./founder-active.sh) ||
    die "founder-active did not answer quiet: no check container; wait and run it again"
  rm -f "$root/.private/founder-quiet.stamp"

  printf 'api-apply: checking %s staged file(s), %s removal(s) in a throwaway %s container\n' "${#files[@]}" "${#removes[@]}" "$image"
  out=$(
    names=()
    while IFS= read -r kv; do
      [ -n "$kv" ] || continue
      grep -qxF -- "$kv" <<<"$image_env" && continue
      k=${kv%%=*}
      case "$k" in PATH | HOME | HOSTNAME | PWD | SHLVL | TERM | _) continue ;; esac
      export "$kv"
      names+=(-e "$k")
    done <<<"$live_env"
    (cd "$scratch" && tar -cf - .) | MSYS_NO_PATHCONV=1 docker run --rm -i --pull never --network none -v "$cache_volume:/var/cache/mypy" \
      ${names[@]+"${names[@]}"} -e PYTHONDONTWRITEBYTECODE=1 -e PYTHONPATH=/tmp/chk -w /tmp/chk "$image" sh -c '
mkdir -p /tmp/chk && tar -xf - -C /tmp/chk || { echo "GATES unpack=1"; exit 0; }
cd /tmp/chk
ruff check .; a=$?
ruff format --check .; b=$?
mypy --cache-dir /var/cache/mypy app; c=$?
h=$(alembic heads 2>&1); d=$?
printf "%s\n" "$h"
n=$(printf "%s\n" "$h" | grep -c "(head)")
python -B -c "
import importlib
import main  # noqa: F401
w = importlib.import_module(\"app.worker.celery_app\")
names = list(w.celery_app.conf.include or [])
for name in names:
    importlib.import_module(name)
print(\"imports: main, app.worker.celery_app and %d included modules\" % len(names))
"; e=$?
f=0
if [ -f app/features/agent/contract.py ]; then python -B -m app.features.agent.contract --check; f=$?; fi
echo "GATES ruff_check=$a ruff_format=$b mypy=$c alembic_heads_exit=$d heads=$n imports=$e contract=$f"' 2>&1
  )
  rc=$?
  printf '%s\n' "$out"
  [ "$rc" -eq 0 ] || die "the check container exited $rc"
  line=$(printf '%s\n' "$out" | grep '^GATES ' | tail -1)
  [ -n "$line" ] || die "the check container printed no exit codes"
  printf 'CHECK %s files=%s removes=%s\n' "${line#GATES }" "${#files[@]}" "${#removes[@]}"
  for kv in ${line#GATES }; do
    k=${kv%%=*}
    v=${kv#*=}
    case "$k" in
      heads) [ "$v" = 1 ] || die "alembic heads shows $v heads, not exactly one" ;;
      *) [ "$v" = 0 ] || die "the staged change does not pass ($k=$v): fix it in the stage and check again" ;;
    esac
  done
  [ "$(key_now)" = "$key" ] || die "the api or the stage changed while it was checked: check again"
  mkdir -p "$pass" || die "cannot write $pass"
  printf 'checked %s\nstage %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$stage" >"$pass/$key"
  printf 'api-apply: passed; pass %s. Next: ./api-apply.sh apply %s (founder-active first)\n' "$key" "$stage"
  exit 0
fi

# apply
key=$(key_now)
[ -f "$pass/$key" ] || die "no check passed for exactly these staged files over the api as it is now: ./api-apply.sh check $stage"
age=$(($(date -u +%s) - $(date -r "$pass/$key" +%s)))
[ "$age" -le "$max_age" ] || die "the check is ${age}s old (over ${max_age}s): check again"
(cd "$stage" && tar --exclude=./.remove -cf - .) | tar -xf - -C "$api" || die "the copy into the api failed (part of it may have landed: look at git status in the api)"
for f in ${removes[@]+"${removes[@]}"}; do rm -f "${api:?}/${f:?}"; done
rm -f "${pass:?}/${key:?}"
at=$(date -u +%H:%M:%S)
watched=0
for f in ${files[@]+"${files[@]}"} ${removes[@]+"${removes[@]}"}; do
  case "$f" in app/*|main.py) watched=1 ;; esac
done
if [ "$watched" = 1 ]; then
  printf 'api-apply: applied %s file(s), %s removal(s) at %s UTC (the api and workers reload now)\n' "${#files[@]}" "${#removes[@]}" "$at"
else
  printf 'api-apply: applied %s file(s), %s removal(s) at %s UTC (no file under app/ or main.py changed: no reload expected)\n' "${#files[@]}" "${#removes[@]}" "$at"
fi
# Check it came back (hard rule 12): a reload starts a moment after the save, so the first answer is read after 5 s
# (kept unconditional: the probe is cheap and the check is the point).
start=$(date -u +%s)
sleep 5
while :; do
  code=$(curl -s -o /dev/null -m 5 -w '%{http_code}' http://localhost:8000/docs 2>/dev/null)
  if [ "$code" = 200 ]; then
    printf 'api-apply: the api answers again (200) at %s UTC\n' "$(date -u +%H:%M:%S)"
    exit 0
  fi
  if [ $(($(date -u +%s) - start)) -ge 120 ]; then
    printf 'api-apply: the api has not answered 200 in 120 s (last %s): touch a watched file under app/ to bring it back, and report the window from %s UTC\n' "${code:-none}" "$at" >&2
    exit 0
  fi
  sleep 2
done
