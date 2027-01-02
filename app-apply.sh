#!/usr/bin/env bash
# The one way app source changes (D-1507): prepared in a stage folder, typechecked in a scratch copy of the app, then
# copied into the app in one step, so the founder's dev server never serves an app that does not compile between saves.
#
#   ./app-apply.sh check <stage>   copy the app's working tree (git's tracked and untracked, not ignored) to a scratch
#                                  folder, link the app's node_modules into it, lay the stage over it, run
#                                  `tsc -b --noEmit` and eslint on the staged .ts/.tsx/.js files there. Both exit 0:
#                                  a pass is recorded for exactly these staged files over exactly the app as it is.
#                                  Never writes into the app.
#   ./app-apply.sh apply <stage>   only with a pass (at most 30 min old) for exactly these staged files over exactly the
#                                  app as it is now: copy every staged file into the app in one step, delete the
#                                  `.remove` paths, print the UTC time (the dev server's reload). The founder-gate hook
#                                  gates this call as a save (a fresh quiet or the founder's grant, no QT on the app lock).
#
# The stage holds files at their app-relative paths (stage/src/lib/x.ts lands on intelcost-app-react/src/lib/x.ts), and
# optionally `.remove`, one app-relative path a line, for files to delete. Only app source is accepted: src/, public/,
# index.html, package.json, the vite, tailwind and postcss configs, tsconfig*.json. An editor or shell save straight into
# those paths is refused by the hook (D-1507), whatever the quiet stamp says.
#
# Exit 0: checked (check) or copied (apply). Exit 1: refused or failed; nothing was written into the app.

set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/.." && pwd)
app="$root/intelcost-app-react"
pass="$root/.private/app-apply"
max_age=1800

die() {
  printf 'app-apply: %s\n' "$*" >&2
  exit 1
}

mode=${1:-}
stage=${2:-}
[ "$mode" = check ] || [ "$mode" = apply ] || die "usage: ./app-apply.sh check|apply <stage folder>"
[ -n "$stage" ] && [ -d "$stage" ] || die "no stage folder: ${stage:-(none given)}"
stage=$(cd "$stage" && pwd)
case "$stage/" in "$app"/*) die "the stage folder must be outside the app repo ($stage)" ;; esac

files=()
while IFS= read -r f; do files+=("$f"); done < <(cd "$stage" && find . -type f ! -path ./.remove | sed 's|^\./||' | LC_ALL=C sort)
removes=()
if [ -f "$stage/.remove" ]; then
  while IFS= read -r f; do
    f=$(printf '%s' "$f" | tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')
    [ -n "$f" ] && removes+=("$f")
  done <"$stage/.remove"
fi
[ ${#files[@]} -gt 0 ] || [ ${#removes[@]} -gt 0 ] || die "nothing staged in $stage"

allowed='^(src/|public/|index\.html$|package\.json$|(vite|tailwind|postcss)\.config\.[cm]?[jt]s$|tsconfig[^/]*\.json$)'
for f in ${files[@]+"${files[@]}"} ${removes[@]+"${removes[@]}"}; do
  case "$f" in /* | *..* | *\\*) die "not an app-relative path: $f" ;; esac
  printf '%s' "$f" | grep -Eq "$allowed" || die "not app source (src/, public/, index.html, package.json, the configs): $f"
done
for f in ${removes[@]+"${removes[@]}"}; do
  [ -e "$stage/$f" ] && die "staged and listed in .remove at once: $f"
done

# The key of a pass: the staged files' paths and contents, the removals, and every file of the app's working tree.
key_now() {
  {
    for f in ${files[@]+"${files[@]}"}; do printf 'S %s %s\n' "$f" "$(sha256sum <"$stage/$f" | cut -d' ' -f1)"; done
    for f in ${removes[@]+"${removes[@]}"}; do printf 'R %s\n' "$f"; done
    (cd "$app" && git ls-files -co --exclude-standard -z | xargs -0 sha256sum 2>/dev/null)
  } | sha256sum | cut -c1-20
}

if [ "$mode" = check ]; then
  key=$(key_now)
  scratch=$(mktemp -d "${TMPDIR:-/tmp}/app-apply.XXXXXX") || die "no scratch folder"
  link="$scratch/node_modules"
  cleanup() {
    # The link comes off first (rmdir on a junction removes the link, never its target), and only then the folder.
    if [ -e "$link" ]; then cmd //c rmdir "$(cygpath -w "$link")" >/dev/null 2>&1; fi
    if [ -e "$link" ]; then
      printf 'app-apply: the node_modules link in %s did not come off; the folder is left in place, not deleted\n' "$scratch" >&2
      return
    fi
    rm -rf "${scratch:?}"
  }
  trap cleanup EXIT
  (cd "$app" && git ls-files -co --exclude-standard -z | tar --null --ignore-failed-read -T - -cf - 2>/dev/null) | tar -xf - -C "$scratch" ||
    die "could not copy the app's working tree to $scratch"
  [ -f "$scratch/package.json" ] || die "the scratch copy has no package.json"
  for f in ${removes[@]+"${removes[@]}"}; do rm -f "${scratch:?}/${f:?}"; done
  (cd "$stage" && tar --exclude=./.remove -cf - .) | tar -xf - -C "$scratch" || die "could not lay the stage over the scratch copy"
  # tsc -b writes its build info under ./node_modules/.tmp/, which is the app's own through the link: in the scratch copy
  # it goes to ./.tsbuild/ instead, so the check writes nothing into the app.
  for t in "$scratch"/tsconfig*.json; do
    [ -f "$t" ] || continue
    sed 's#\./node_modules/\.tmp/#./.tsbuild/#g' "$t" >"$t.next" && mv -f "$t.next" "$t" || die "could not point $t's build info into the scratch copy"
  done
  if grep -q 'node_modules/\.tmp' "$scratch"/tsconfig*.json 2>/dev/null; then die "a tsconfig still writes into node_modules/.tmp"; fi
  # //J: Git Bash rewrites a lone /J into a path.
  cmd //c mklink //J "$(cygpath -w "$link")" "$(cygpath -w "$app/node_modules")" >/dev/null 2>&1
  [ -d "$link/typescript" ] || die "could not link the app's node_modules into $scratch"

  printf 'app-apply: checking %s staged file(s), %s removal(s) in %s\n' "${#files[@]}" "${#removes[@]}" "$scratch"
  # tsc and eslint at the same time: both only read the scratch copy. Each one's output is kept and printed whole, and
  # each exit code is read from its own process.
  (cd "$scratch" && exec npx tsc -b --noEmit) >"$scratch/.tsc.log" 2>&1 &
  tsc_pid=$!
  lintable=()
  for f in ${files[@]+"${files[@]}"}; do case "$f" in src/*.ts | src/*.tsx | src/*.js | src/*.jsx | src/*.mjs) lintable+=("$f") ;; esac; done
  lint_exit=0
  if [ ${#lintable[@]} -gt 0 ]; then
    (cd "$scratch" && npx eslint "${lintable[@]}")
    lint_exit=$?
  fi
  wait "$tsc_pid"
  tsc_exit=$?
  cat "$scratch/.tsc.log"
  printf 'CHECK tsc=%s eslint=%s files=%s removes=%s\n' "$tsc_exit" "$lint_exit" "${#files[@]}" "${#removes[@]}"
  [ "$tsc_exit" = 0 ] && [ "$lint_exit" = 0 ] || die "the staged change does not pass (tsc=$tsc_exit eslint=$lint_exit): fix it in the stage and check again"
  [ "$(key_now)" = "$key" ] || die "the app or the stage changed while it was checked: check again"
  mkdir -p "$pass" || die "cannot write $pass"
  printf 'checked %s\nstage %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$stage" >"$pass/$key"
  printf 'app-apply: passed; pass %s. Next: ./app-apply.sh apply %s (founder-active first)\n' "$key" "$stage"
  exit 0
fi

# apply
key=$(key_now)
[ -f "$pass/$key" ] || die "no check passed for exactly these staged files over the app as it is now: ./app-apply.sh check $stage"
age=$(($(date -u +%s) - $(date -r "$pass/$key" +%s)))
[ "$age" -le "$max_age" ] || die "the check is ${age}s old (over ${max_age}s): check again"
(cd "$stage" && tar --exclude=./.remove -cf - .) | tar -xf - -C "$app" || die "the copy into the app failed (part of it may have landed: look at git status in the app)"
for f in ${removes[@]+"${removes[@]}"}; do rm -f "${app:?}/${f:?}"; done
rm -f "${pass:?}/${key:?}"
printf 'app-apply: applied %s file(s), %s removal(s) at %s UTC (the dev server reloads now)\n' "${#files[@]}" "${#removes[@]}" "$(date -u +%H:%M:%S)"
