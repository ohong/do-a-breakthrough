# Wave 2 denominator-15 search

The search tested locally three-packable weighted bipartite multigraphs with exact `n=3` and at least one vertex with `S_5 > 1`. It used the same matrices for D15_3 and D15_4. The matched extension adds `8/15` to `{11,5,4}/15`. G1 is a separate high-degree probe with rates `{13,9,7,3}/16`.

## Exact CEGAR

| Stratum | Matrices per alphabet | D15_3 UNSAT_TOPOLOGY / UNKNOWN | D15_4 UNSAT_TOPOLOGY / UNKNOWN |
| --- | ---: | ---: | ---: |
| Connected 3×3, eight edges, Δ ≥ 6 | 23 | 13 / 10 | 9 / 14 |
| Ranked 3×3, 3×4, and 4×4 | 9 | 0 / 9 | 0 / 9 |
| Total | 32 | 13 / 19 | 9 / 23 |

The runs reported zero `SAT_WITNESS` results. Nine matrices reached `UNSAT_TOPOLOGY` for both alphabets, and four reached it for D15_3 only. `UNSAT_TOPOLOGY` means Z3 reported that the constrained master had exhausted its weight space after blocking known colourings. The result lacks an independent proof certificate. The eight-edge stratum has complete topology enumeration under its stated restrictions. Its weighted search remains incomplete.

## Endpoint-slack comparison

The score is the best endpoint capacity available for the omitted edge in one colouring of `G-e`, minus the edge weight. A nonnegative score yields a legal extension at the maximizing colour. For each weight assignment the experiment maximizes over the sampled colourings, then minimizes that sample maximum over assignments. Negative sampled slack leaves open the existence of a legal extension from a different colouring. Every negative sample score triggers a bounded exact Z3 query.

| Alphabet | Arm | Proposals | Distinct assignments per arm summed over topologies | All four rates | Assignments at minimum slack | Exact Z3 calls |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| D15_3 | Guided | 41,029 | 13,572 | — | 11,915 | 9 |
| D15_3 | Unguided | 34,777 | 11,587 | — | 2,595 | 9 |
| D15_4 | Guided | 35,891 | 11,337 | 10,431 | 10,484 | 9 |
| D15_4 | Unguided | 29,651 | 9,912 | 9,511 | 1,399 | 9 |

Each arm ran on all nine ranked topologies per alphabet. Both arms reached `4/15` on every denominator-15 topology. All 36 exact Z3 calls found a five-colouring. The recorded minima describe the sampled objective. Heavy-first traversal with colour-use symmetry breaking prefers assignments with fewer colours, which can give the omitted edge a common free colour and a score of `1 − w(e)`. The data show a shift in the sampled distribution and identical best scores. They provide no evidence of a harder instance by exact colouring.

## G1 probe

Four matrices with maximum degree at least 11 entered CEGAR. All four returned `UNKNOWN` with `master solver: canceled`. The same four matrices ran in each heuristic arm. The guided arm visited 9,541 distinct assignments across the four matrices, including 7,944 with all four rates. The unguided arm visited 8,735, including 7,153 with all four rates. Every pair reached a minimum of `3/16`. Each arm made four exact Z3 calls and each call found a five-colouring.

All 44 heuristic arms ended with `total time limit`. No production witness was emitted. The synthetic control uses three parallel edges of weight `3/5` and a two-colour target. The standalone verifier confirmed that control in three nodes. Exact denominators, selection rules, durations, and every recorded solver-limit reason appear in the [experiment manifest](../results/2026-12-09-wave2-denom15/manifest.md).
