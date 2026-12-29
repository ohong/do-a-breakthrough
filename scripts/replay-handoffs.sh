#!/usr/bin/env bash
set -euo pipefail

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

python3 - weighted-clos-counterexample/results/2026-12-09-three-weight-cegar <<'PYTHON'
import hashlib
from pathlib import Path
import sys

directory = Path(sys.argv[1])
entries = [line.split() for line in (directory / "manifest.sha256").read_text().splitlines()]
names = [name for _, name in entries]
if len(names) != 7 or set(names) != {path.name for path in directory.glob("*.json")}:
    sys.exit("experiment checksum manifest must list all seven JSON artifacts once")
for expected, name in entries:
    actual = hashlib.sha256((directory / name).read_bytes()).hexdigest()
    if actual != expected:
        sys.exit(f"SHA-256 mismatch: {name}")
print(f"Weighted Clos experiment checksums: {len(names)}/{len(names)} OK")
PYTHON

python3 weighted-clos-counterexample/code/search_n3_guided.py --mode controls
python3 -m unittest discover -s weighted-clos-counterexample/code -p 'test_search_n3_guided.py' -v
(
    cd weighted-clos-counterexample/results/2026-12-09-wave2-denom15
    shasum -a 256 -c manifest.sha256
)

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
python3 - "$results" <<'PYTHON'
import hashlib
from pathlib import Path
import sys

directory = Path(sys.argv[1])
expected_names = {"orbits-and-certificates.json", "independent-audit.json", "manifest.md"}
entries = [line.split() for line in (directory / "manifest.sha256").read_text().splitlines() if line.strip()]
names = [name for _, name in entries]
if len(names) != len(expected_names) or set(names) != expected_names:
    sys.exit("slack-eight checksum manifest must list all three expected artifacts once")
for expected, name in entries:
    actual = hashlib.sha256((directory / name).read_bytes()).hexdigest()
    if actual != expected:
        sys.exit(f"SHA-256 mismatch: {name}")
print(f"Szymanski slack-eight checksums: {len(names)}/{len(names)} OK")
PYTHON
python3 -B code/slack_eight.py --output "$work/slack-eight-orbits.json"
cmp "$results/orbits-and-certificates.json" "$work/slack-eight-orbits.json"
python3 -B code/audit_slack_eight.py --require-all-shortest "$results/orbits-and-certificates.json" --output "$work/slack-eight-audit.json"
cmp "$results/independent-audit.json" "$work/slack-eight-audit.json"
python3 -B -m unittest discover -s code -p 'test_slack_eight.py' -v

d_plus_two=results/2026-12-09-d-plus-two
(cd "$d_plus_two" && shasum -a 256 -c manifest.sha256)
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
(
    cd results/2026-12-09-wave2-screening
    shasum -a 256 -c manifest.sha256
)
