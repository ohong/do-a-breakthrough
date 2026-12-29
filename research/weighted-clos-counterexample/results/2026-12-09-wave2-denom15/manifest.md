# Wave 2 weighted Clos search evidence

Base commit `0d84e36`. Seed `20261209`. Python 3.15.2 and Z3 5.4.1 on macOS. The commands allocate a combined 125-second wall-clock budget. Each JSON records the observed elapsed time, parameters, selected matrices, and outcomes. Output files use exclusive creation. The denominator-15 CEGAR artifact is from the original run. The guided comparison and G1 artifacts are from the audit rerun.

| Alphabet | Integer numerators | Denominator |
| --- | --- | ---: |
| D15_3 | 11, 5, 4 | 15 |
| D15_4 | 11, 8, 5, 4 | 15 |
| G1 | 13, 9, 7, 3 | 16 |

Run from the repository root. The commands write to a fresh temporary directory.

```sh
root=research/weighted-clos-counterexample
out=$(mktemp -d "${TMPDIR:-/tmp}/clos.XXXXXX")
echo "$out"
export PYTHONDONTWRITEBYTECODE=1
python3 "$root/code/search_n3_guided.py" --mode matched-cegar --seed 20261209 --total-seconds 42 --output "$out/matched-cegar-d15.json"
python3 "$root/code/search_n3_guided.py" --mode guided-compare --seed 20261209 --total-seconds 57 --max-proposals 100000 --output "$out/guided-compare-d15.json"
python3 "$root/code/search_n3_guided.py" --mode g1-probe --seed 20261209 --total-seconds 26 --samples-per-shape 2 --max-proposals 100000 --output "$out/g1-probe.json"
```

## Topology and weight selection

- Exhaustive topology enumeration covers connected 3×3 matrices with eight edges and maximum degree at least six, modulo independent row and column permutations. Side swaps may leave both representatives. The 23 matrices are shared between D15_3 and D15_4. Solver limits leave some of their weight spaces unresolved.
- For each of 3×3, 3×4, and 4×4, the denominator-15 selector draws 96 connected matrices with 12–24 edges by cycling over edge counts. It uses a random spanning tree and fills shuffled slots up to multiplicity four. It filters to maximum degree 6–9 and canonicalizes by row and column permutations.
- For each surviving matrix, the selector tries violating local profiles at each vertex with the other edges initially at the lightest rate. It also tries merging those assignments by taking the edgewise maximum. It keeps only locally three-packable assignments with exact `n=3` and some `S_5 > 1`. Ranking uses the largest observed count of violating vertices in D15_4, then the number of vertices of degree at least six, then the canonical matrix. Both denominator-15 alphabets must admit a seed. The three selected matrices per shape have four or five observed violating vertices.
- The G1 selector draws 160 connected matrices per shape in 3×3 and 3×4. It cycles through 17–24 edges, uses multiplicity at most six, and filters to maximum degree 11–15. The same ranking method uses G1 profiles. It takes two matrices per shape.
- Each guided pair shares its alphabet, topology, initial weight assignment, omitted edge, seed, and time slot. The first heaviest edge in the seed remains omitted. Run order alternates within each alphabet. Each arm receives a fresh nominal time allowance. The runner reserves 10% of the post-selection budget on runs with heuristic arms, then marks any pair clipped by the global deadline `incomplete_due_to_total_budget=true` so downstream summaries can exclude clipped pairs. The sampler traverses feasible assignments in decreasing weight order, with seeded tie-breaking, and takes up to eight globally colour-symmetry-broken colourings per trial. It records the maximum reinsertion slack per trial, the histogram of those maxima, and the minimum over trials. Four-rate usage counts distinct visited assignments within each arm. The unrestricted CEGAR comparison includes D15_4 assignments that omit one or more rates.
- Each arm scores valid proposals and checks candidates with negative slack, no sampled colouring, or a new best score using Z3. Guidance accepts non-increasing scores and can restart from one of the last 16 accepted states on a periodic rejected proposal. The unguided walk accepts each new valid proposal. Equal time budgets give the two arms different proposal counts. The seed fixes the proposal mechanism, while solver and wall-clock cutoffs can change run lengths.

## Overlap

- Denominator-15 CEGAR inputs overlap on 32 of 32 matrices, including the 23 enumerated and nine ranked matrices. The same nine ranked matrices appear in both heuristic arms for both alphabets.
- The four selected G1 matrices appear in its exact phase and in both heuristic arms.

## Observed limits and score coverage

| Verbatim CEGAR reason | D15_3 | D15_4 | G1 |
| --- | ---: | ---: | ---: |
| `master solver: canceled` | 11 | 9 | 3 |
| `master solver: timeout` | 0 | 3 | 0 |
| `topology time limit` | 5 | 7 | 1 |
| `colour checker: timeout` | 3 | 4 | 0 |

Observed runtime was 38.897032 seconds for matched CEGAR, 51.812502 seconds for guided comparison, and 23.594434 seconds for G1. Z3 timeouts apply to the solver check. Time limits are cooperative and the CLI reports elapsed time before serializing JSON.

All 22 matched pairs finished with both arms reaching `arm_time_limit` and no global truncations (`D15_3`: 13,353 guided / 11,172 unguided distinct candidates; `D15_4`: 10,069 / 13,914 distinct with 9,666 / 13,498 four-rate; `G1`: 8,081 / 8,472 distinct with 6,734 / 6,926 four-rate). The recorded arm expiry detail was `total time limit` in all 44 arms. The nominal allowance was 1.413225 seconds per denominator-15 arm and 1.947725 seconds per G1 arm. The largest within-pair elapsed difference was 0.061833 seconds (4.38% of nominal) in the denominator-15 runs and 0.033136 seconds (1.70%) in G1. Arm expiry interrupted 13 denominator-15 candidates and one G1 candidate before a verdict. All 44 arms record exactly one verdict per distinct candidate.

Every completed trial found a colour empty at both endpoints of the omitted edge. The trial maximum equalled `1 - w(e)` in 48,495/48,495 denominator-15 trials and 16,552/16,552 G1 trials, or 65,047/65,047 overall (100%). The score histograms measure the omitted edge's weight distribution.

Solver UNSAT reports for topology weight spaces have no independent proof certificates.
