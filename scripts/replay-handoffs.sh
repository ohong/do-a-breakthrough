#!/usr/bin/env bash
set -euo pipefail

check_manifest() (
    cd "$1" || exit 1
    shift
    # shasum checks only the files listed in the manifest.
    python3 -B - "$@" <<'PYTHON' || exit 1
from pathlib import Path
import re
import sys

directory = Path.cwd()
expected = set(sys.argv[1:])
manifest = Path("manifest.sha256")
for name in expected | {manifest.name}:
    path = Path(name)
    if path.is_symlink() or not path.is_file():
        sys.exit(f"{directory.name}: expected a regular file: {name}")
for path in directory.glob("*.json"):
    if path.name not in expected:
        sys.exit(f"{directory.name}: unexpected JSON artifact: {path.name}")

remaining = expected.copy()
with manifest.open("rb") as entries:
    for number, line in enumerate(entries, 1):
        match = re.fullmatch(rb"[0-9a-f]{64}  ([a-z0-9.-]+)\n?", line)
        if not match:
            sys.exit(f"{directory.name}: malformed checksum on line {number}")
        name = match[1].decode("ascii")
        if name not in remaining:
            sys.exit(f"{directory.name}: unexpected or duplicate checksum entry: {name}")
        remaining.remove(name)
if remaining:
    sys.exit(f"{directory.name}: missing checksum for {', '.join(sorted(remaining))}")
PYTHON
    shasum -a 256 -c manifest.sha256
)

root=$(git rev-parse --show-toplevel)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git -C "$root" archive HEAD -- research | tar -x -C "$work"
cd "$work/research"

node --test amnesiac-flooding-counterexample/code/simulator.test.js
node amnesiac-flooding-counterexample/code/cli.js

python3 weighted-clos-counterexample/code/search_n3.py --mode controls --output "$work/controls.json"
python3 -c 'import json, sys; sys.exit(0 if json.load(open(sys.argv[1]))["passed"] else 1)' "$work/controls.json"

python3 weighted-clos-counterexample/code/screen_alphabets.py --mode controls
python3 -m unittest discover -s weighted-clos-counterexample/code -p 'test_weighted_clos_n3.py' -v
python3 weighted-clos-counterexample/code/search_n3_alphabet.py --mode controls --output "$work/alphabet-controls.json"
python3 -c 'import json, sys; sys.exit(0 if json.load(open(sys.argv[1]))["passed"] is True else 1)' "$work/alphabet-controls.json"

check_manifest weighted-clos-counterexample/results/2026-12-09-three-weight-cegar \
    alphabet-scan.json f1-exhaustive-2x3.json f1-exhaustive-small.json \
    f1-expanded.json f1-survey.json f2-expanded.json f2-survey.json
echo 'Weighted Clos experiment checksums: 7/7 OK'

python3 weighted-clos-counterexample/code/search_n3_guided.py --mode controls
python3 -m unittest discover -s weighted-clos-counterexample/code -p 'test_search_n3_guided.py' -v
check_manifest weighted-clos-counterexample/results/2026-12-09-wave2-denom15 \
    matched-cegar-d15.json guided-compare-d15.json g1-probe.json manifest.md

cd szymanski-conjecture
results=results/2026-07-23-exact-routing
python3 code/independent_verify.py certificates "$results" \
    --require-calibration-batch \
    --require-shortest-witness audit-q5-high-distance-random-a-shortest-path-search-240s.json \
    --output "$work/certificates.json"
cmp "$results/audit-certificate-verification.json" "$work/certificates.json"

results=results/2026-07-23-slack-six
python3 code/audit_slack_six.py "$results/exhaustive-and-lifts.json" --output "$work/slack-six-audit.json"
cmp "$results/independent-audit.json" "$work/slack-six-audit.json"

results=results/2026-12-09-slack-eight
check_manifest "$results" orbits-and-certificates.json independent-audit.json manifest.md
echo 'Szymanski slack-eight checksums: 3/3 OK'
python3 -B code/slack_eight.py --output "$work/slack-eight-orbits.json"
cmp "$results/orbits-and-certificates.json" "$work/slack-eight-orbits.json"
python3 -B code/audit_slack_eight.py --require-all-shortest "$results/orbits-and-certificates.json" --output "$work/slack-eight-audit.json"
cmp "$results/independent-audit.json" "$work/slack-eight-audit.json"
python3 -B -m unittest discover -s code -p 'test_slack_eight.py' -v

d_plus_two=results/2026-12-09-d-plus-two
check_manifest "$d_plus_two" base-q2.json base-q3.json fixed-pair-q3.json residual-q4.json stress.json
python3 -B code/audit_d_plus_two.py "$d_plus_two"
python3 -B -m unittest discover -s code -p 'test_d_plus_two.py' -v
cd "$work/research/weighted-clos-counterexample"
python3 code/screen_alphabets.py --mode wave2-controls | python3 -c '
import json
import sys

result = json.load(sys.stdin)
if result["passed"] is not True:
    sys.exit("Wave 2 alphabet controls failed")
count = len(result["targets"])
print(f"Wave 2 alphabet controls: {count} passed")
'
python3 code/test_screen_alphabets_wave2.py
check_manifest results/2026-12-09-wave2-screening \
    four-weight-targets.json manifest.md wave1-families-rescreen.json
