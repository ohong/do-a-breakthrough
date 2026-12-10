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

| Alphabet | Arm | Proposals | Distinct assignments summed over topologies | All four rates | Assignments at minimum slack | Exact Z3 calls |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| D15_3 | Guided | 39,937 | 13,353 | — | 11,544 | 9 |
| D15_3 | Unguided | 33,101 | 11,172 | — | 2,561 | 9 |
| D15_4 | Guided | 29,551 | 10,069 | 9,666 | 9,299 | 9 |
| D15_4 | Unguided | 40,921 | 13,914 | 13,498 | 2,247 | 9 |
| G1 | Guided | 41,167 | 8,081 | 6,734 | 6,983 | 4 |
| G1 | Unguided | 44,327 | 8,472 | 6,926 | 1,111 | 4 |

Each arm ran on all nine ranked topologies per denominator-15 alphabet and all four G1 topologies. The runner alternated arm order within each alphabet. All 22 pairs had equal nominal allowances and completed without global truncation. The maximum elapsed difference between paired arms was 61.833 ms across denominator-15 and 33.136 ms for G1.

A sampled colouring had a common empty colour at the endpoints of the omitted edge in 65,047/65,047 completed trials (100%). This held in 48,495/48,495 denominator-15 trials and 16,552/16,552 G1 trials. The maximum sampled score therefore always equalled `1 - w(e)`. The histograms measure the omitted edge's weight distribution. Both arms reached `4/15` on every denominator-15 topology and `3/16` on every G1 topology. Guidance shifted the weight distribution without finding a lower minimum. Every exact Z3 call found a five-colouring.

## G1 probe

Four matrices with maximum degree at least 11 entered CEGAR. All four returned `UNKNOWN`, three with `master solver: canceled` and one with `topology time limit`. The same four matrices ran in each heuristic arm.

All 44 heuristic arms reached `arm_time_limit`. Fourteen distinct candidates were interrupted before a verdict and counted as `UNKNOWN`. No production witness was emitted. The synthetic control uses three parallel edges of weight `3/5` and a two-colour target. The standalone verifier confirmed that control in three nodes. Exact denominators, selection rules, durations, and recorded solver limits appear in the [experiment manifest](../results/2026-12-09-wave2-denom15/manifest.md).
