#!/bin/sh
# Only builds/runs our Linux mock-host, never game binaries or Windows.
set -eu
[ "$#" -eq 1 ] || { echo "usage: $0 <authored-probe-source-tree>" >&2; exit 2; }
probe="$1"
here="$(CDPATH='' cd -- "$(dirname "$0")/.." && pwd)"
temp="$(mktemp -d)"
trap 'rm -rf -- "$temp"' EXIT HUP INT TERM
# Copy only pinned authored inputs before compiling. Never compile directly from a supplied tree.
PYTHONPATH="$here/tools" PYTHONDONTWRITEBYTECODE=1 python3 - "$probe" "$temp" <<'PIN'
from pathlib import Path
from hashlib import sha256
import sys
from nb_callback_acceptance import SOURCE_PINS, read_local
root, private = map(Path,sys.argv[1:])
pins = {f'src/{name}': digest for name,digest in SOURCE_PINS.items()}
pins['tests/union_mock.hpp'] = '470ebd73c918f424c3ab5a3b0cfe66a77f6d22c099959d2c0db3fcfdb73207c2'
for rel,digest in pins.items():
    raw = read_local(root/rel)
    if sha256(raw).hexdigest()!=digest:
        raise SystemExit('authored source or mock digest mismatch')
    path=private/rel
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(raw)
PIN
"${CXX:-c++}" -std=c++20 -Wall -Wextra -Wpedantic -Werror \
  -DGOTHICAI_NB_HOST_MOCK=1 -I "$temp/src" -I "$temp/tests" \
  "$temp/src/union_entry.cpp" "$here/tests/nb_callback_acceptance_host.cpp" -o "$temp/host"
for test in first_cycle first_cycle_with_level abort_before_end missing_barrier late_callback wrong_engine; do
    "$temp/host" "$test" > "$temp/$test.jsonl"
    plan=first_cycle
    [ "$test" != first_cycle_with_level ] || plan="$test"
    status=0
    python3 "$here/tools/nb_callback_acceptance.py" "$temp/$test.jsonl" \
      --source-root "$temp/src" --plan "$plan" > "$temp/$test.report" || status=$?
    case "$test" in
      first_cycle|first_cycle_with_level) [ "$status" -eq 0 ] ;;
      *) [ "$status" -eq 2 ] ;;
    esac
    python3 - "$test" "$temp/$test.report" <<'PYTEST'
import json,sys
case, path = sys.argv[1:]
with open(path) as f:
    r = json.load(f)
want={'first_cycle':('pattern_matches_only',7), 'first_cycle_with_level':('pattern_matches_only',9),
      'abort_before_end':('incomplete',5), 'missing_barrier':('rejected',4),
      'late_callback':('rejected',7), 'wrong_engine':('incomplete',0)}
assert (r['result'],r['matched_steps'])==want[case],r
assert r['authored_source']=='matches_authored_source' and not r['native_ready'],r
print(case, r['result'], r['matched_steps'], r['reason'])
PYTEST
done
