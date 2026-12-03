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

cd szymanski-conjecture
results=results/2026-07-23-exact-routing
python3 code/independent_verify.py certificates "$results" --output "$work/certificates.json"
cmp "$results/audit-certificate-verification.json" "$work/certificates.json"
