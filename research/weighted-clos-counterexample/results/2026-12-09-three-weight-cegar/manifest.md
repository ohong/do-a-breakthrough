# Three-weight CEGAR experiment, 2026-12-09

Target: exact local bin number three and five global colours. All production
runs use the sound \(S>1\) constraint. Sorting indices within each endpoint
pair quotients permutations of parallel edges. Each UNSAT result exhausts
the constrained alphabet assignments on its topology. The block-of-five
criterion covers the other assignments. Topology-level Z3 UNSAT responses
have no independent proof objects.

Environment: local Python with Z3 5.4.1, seed 20261209. No Docker.
Selection is deterministic. Wall-clock limits can change solver outcomes.

| Run | Scope | Searched | UNSAT_TOPOLOGY | UNKNOWN | SAT_WITNESS |
|---|---|---:|---:|---:|---:|
| F1 expanded | Sampled, 5 shapes, 12/17/22 edges, maximum degree 6–9 | 65 | 55 | 10 | 0 |
| F2 expanded | Sampled, 3 shapes, 13/18/22 edges, maximum degree 11–15 | 25 | 21 | 4 | 0 |
| F1 small | Exhaustive, connected \(2\times3\) and \(2\times4\), 12 edges, cell cap two, \(\Delta\ge6\) | 15 | 15 | 0 | 0 |
| F1 pilot | First selected topology per eligible F1 bucket | 13 | 13 | 0 | 0 |
| F2 pilot | First selected topology per eligible F2 bucket | 7 | 7 | 0 | 0 |
| F1 fixed calibration | Unique matrix in the \(2\times3\) exhaustive stratum | 1 | 1 | 0 | 0 |

These denominators are per run. The pilots overlap the expanded runs.
The fixed calibration repeats one exhaustive topology. The exhaustive and
sampled scopes may overlap.

F1 expanded draws 1,200 connected matrices with entries at most nine.
There were 711 eligible draws, 705 distinct eligible labelled matrices,
and 646 eligible sampled row/column isomorphism classes. The two 22-edge
buckets with two rows cannot satisfy the maximum degree cap of nine.
F2 expanded draws 2,700 connected matrices with entries at most seven.
There were 843 eligible draws, 776 distinct eligible labelled matrices,
and 542 eligible sampled row/column isomorphism classes. The 13-edge
\(2\times3\) and \(3\times3\) samples contain zero eligible draws.
Ranking favours more vertices at or above the degree threshold. All 65
and 25 selections were searched.

The exhaustive strata start from \(3^6=729\) and \(3^8=6,561\) labelled
arrays. Exactly 1 and 266 arrays have 12 edges. After filtering for
connectivity and maximum degree at least six, 1 and 262 remain, giving
1 and 14 row/column isomorphism classes. All were searched.

The expanded runs took 70.951769 and 35.069864 seconds and ran concurrently.
The separate exhaustive run took 8.812238 seconds. F1 logged five
"topology time limit", three "colour checker: timeout", and two
"master solver: canceled" outcomes. F2 logged one "topology time limit",
one "colour checker: timeout", and two "master solver: canceled" outcomes.
The JSON files retain each reason verbatim and give the exact matrix.

The alphabet scan covers all 1,807 distinct mixed three-weight alphabets
with a common denominator at most 16. It reports 206 block-only
eliminations, 870 divisible-light-only eliminations, 473 by both, and
258 survivors across 88 exact one-bin profile families.

## Reproduction

Run from the weighted Clos research directory. Use a fresh output path.

~~~sh
out=$(mktemp -d)
export PYTHONDONTWRITEBYTECODE=1
python3 code/screen_alphabets.py --mode scan --max-denom 16 > "$out/alphabet-scan.json"
python3 code/search_n3_alphabet.py --mode survey --alphabet 9/12,6/12,4/12 --topology-seconds 4 --total-seconds 65 --output "$out/f1-survey.json"
python3 code/search_n3_alphabet.py --mode survey --alphabet 13/16,7/16,3/16 --shapes 2x3,2x4,3x3 --edges 13 18 22 --min-degree 11 --pool 300 --max-multiplicity 7 --topology-seconds 5 --total-seconds 48 --output "$out/f2-survey.json"
python3 code/search_n3_alphabet.py --mode fixed --alphabet 9/12,6/12,4/12 --matrix '2,2,2;2,2,2' --topology-seconds 5 --output "$out/f1-exhaustive-2x3.json"
python3 code/search_n3_alphabet.py --mode survey --alphabet 9/12,6/12,4/12 --topology-seconds 4 --total-seconds 80 --per-bucket 5 --output "$out/f1-expanded.json"
python3 code/search_n3_alphabet.py --mode survey --alphabet 13/16,7/16,3/16 --shapes 2x3,2x4,3x3 --edges 13 18 22 --min-degree 11 --pool 300 --max-multiplicity 7 --per-bucket 4 --topology-seconds 5 --total-seconds 35 --output "$out/f2-expanded.json"
~~~

To reproduce the exhaustive topology set and solver outcomes, enumerate the
filtered matrices in lexicographic order and use the first representative
per row/column isomorphism class. These commands print each tested matrix
and result. The original run used a 30-second overall cap.

~~~sh
PYTHONPATH=code python3 - <<'PY'
from itertools import product
import json
from time import monotonic

from screen_alphabets import alphabet
from search_cegar import is_connected, topology_from_multiplicities
from search_n3_alphabet import SearchConfig, canonical_key, solve, vertices

weights = alphabet("9/12,6/12,4/12")
config = SearchConfig(5, 20261209, 3000, 3, 100000, 0)
deadline = monotonic() + 30
for left, right in ((2, 3), (2, 4)):
    eligible = {}
    for matrix in product(range(3), repeat=left * right):
        if sum(matrix) != 12:
            continue
        topology = topology_from_multiplicities(left, right, matrix)
        degrees = [len(topology.incident_edges(s, v)) for s, v in vertices(topology)]
        if min(degrees) > 0 and max(degrees) >= 6 and is_connected(topology):
            eligible.setdefault(canonical_key(topology), topology)
    for _, topology in sorted(eligible.items()):
        print(json.dumps(solve(topology, config, weights, True, deadline)))
PY
~~~

## SHA-256 checksums

~~~
3e60a63cf96ba3adbd65fd25a1fb1360fe6766937e1ab9a7cffe43454cc253dd  ./alphabet-scan.json
df35d7e36f9acd3a31adeaab326fbe15aa237828b70797b03eebdc72584c5efd  ./f1-exhaustive-2x3.json
c96dfa91ba25ee9e18907fd40bde97b3b62645e11474586638cded088a8eabe1  ./f1-exhaustive-small.json
1715bbbd709d7714bf0c73b06d95bd119bd5e050e53f9c4f13709c6d487dcb34  ./f1-expanded.json
d0237c5fc5e2b7064800de15a09296cfddfc7f67197716efebf4030e5892a663  ./f1-survey.json
2a6ccd391456e9fc4498b752aa10155f874112f860bf4bf38ffedf7b89ed93a4  ./f2-expanded.json
cbfe2dce1bd711d0203fa36c9dfe486cc53a5313300509a1848f2deb66a1bb80  ./f2-survey.json
~~~
