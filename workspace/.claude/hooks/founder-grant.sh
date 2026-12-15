#!/usr/bin/env bash
# UserPromptSubmit hook (D-1492): the founder's message "override gate" grants the founder gate override for 30
# minutes; "override gate off" withdraws it. The work is in founder-grant.js beside this file.
here="$(cd "$(dirname "$0")" && pwd)"
command -v node >/dev/null 2>&1 || exit 0
node "$here/founder-grant.js"
exit 0
