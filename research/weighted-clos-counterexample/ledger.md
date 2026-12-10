# Research ledger

Last updated: 2026-12-09

## Claim status

| Claim | Status | Evidence |
|---|---|---|
| Feige--Singh Conjecture 1.1 has the statement copied in `contract.md` | proved | ESA 2008 primary PDF, Conjecture 1.1 |
| The same multirate Clos statement was still called a popular conjecture in 2024 | proved | PODC 2024, §6 |
| No resolution was found through 2026-07-23 | tested | exact-title and equivalent-form web searches |
| The \(n=2\) case satisfies the conjectured three-colour bound | proved | Ngo--Vu 2003, \(m(2,r)=3\) |
| A finite \(n=3\) counterexample exists | conjectured | no witness found |
| Every pair-conflict graph at local parameter \(n\) is \((n+1)\)-colourable | proved | `notes/pair5-theory.md` |
| Every locally feasible \(\{3/5,2/5\}\) instance is five-colourable at \(n=3\) | proved | `notes/marked-b5-theory.md` |
| Any candidate emitted by search is correct | blocked | no candidate; verification machinery audited |
| Any correct candidate is novel | blocked | requires final construction-specific search and expert review |

## Three-weight follow-up

- The mixed two-rate argument recovers a known special case of Lin et al.
  The block-of-five criterion gives the known all-light bound and the
  necessary \(S>1\) condition for every five-colour counterexample.
  Exact constructive tests exercise both arguments. The arguments have
  no formal proof artifacts. [Alphabet reductions](notes/alphabet-reductions.md)
- Exact profiles eliminate A1–A5 by block maxima and B1–B3 by light
  divisibility. B3 passes both elimination criteria. The selected
  Wave 1 survivors were \(\{9,6,4\}/12\) and \(\{13,7,3\}/16\), with minimum
  violating degrees six and eleven.
- F1 sampled 65 classes, with 55 UNSAT, 10 UNKNOWN and zero witnesses.
  F2 sampled 25 classes, with 21 UNSAT, four UNKNOWN and zero witnesses.
  The exact 12-edge small stratum exhausted 15 classes under the cell
  cap of two, all UNSAT. Pilot runs overlap the expanded samples.
  [Experiment manifest](results/2026-12-09-three-weight-cegar/manifest.md)
- Topology-level UNSAT has no independently checkable Z3 proof object.
  The standalone exact witness checker passed the synthetic control
  and the production search emitted zero witnesses.

## Wave 2 screening

| Claim | Mathematical status | Verification |
|---|---|---|
| Two-row \(2n-1\)-colour construction for arbitrary weights | Deductive argument | Exact rational construction tests. Formal proof artifact pending. |
| Five-colourability of G2 and F1 | Split-and-greedy certificate | Independent full-profile enumeration and constructive tests |
| Four Wave 1 families eliminated, 63 alphabets | One-bin equivalence transfer | Independent certificate replay |
| \(\{11,5,4\}/15\) and \(\{11,8,5,4\}/15\) survive with minimum violating degree six | Named frontier | Exact local screening |
| Heavy isolation for arbitrary light alphabets | Unproved | G2 uses a complete alphabet-specific local table |

[Arguments and scope](notes/wave2-reductions.md) ·
[Screening catalog](results/2026-12-09-wave2-screening/manifest.md)

## Approach-family registry

| ID | Family | Core mechanism | Next falsifiable claim | Artifact | Status | Blocker |
|---|---|---|---|---|---|---|
| A | Exact synthesis | CEGAR over rational weights and local three-bin packings for fixed bipartite multigraphs | Some topology admits locally 3-packable weights but no global 5-colouring | `code/search_n3.py`, `notes/n3-search.md` | tested | no topology/size bound |
| B | Discrete denominator search | Enumerate small rational weights with bounded denominators and test every global colouring | A richer finite alphabet contains an \(n=3\) obstruction | `code/search_discrete.py` | retired pilot | current implementation is only \(n=2\) |
| C | Pair-conflict construction | Force chromatic number six using pairwise overloads | A representable 6-chromatic conflict graph exists | `notes/pair5-theory.md` | refuted | all such graphs are \((n+1)\)-colourable |
| D | Fixed \(3/5,2/5\) construction | Encode heavy matchings and light degree-two colour classes | A marked bipartite graph has no five-colouring | `notes/marked-b5-theory.md` | refuted | factorization gives five colours universally |
| E | Minimal-counterexample theory | Use deletion saturation, density orientation, and bridge reductions | A bounded normal form supports complete search | `notes/higher-order-theory.md` | proved / blocked | no finite degree or weight-alphabet bound |
| F | Hostile verification | Differentially audit exact master, checker, block clauses, and backtracker | Every emitted candidate is independently rejected or certified | `notes/n3-verification-audit.md` | tested | no candidate; Z3 UNSAT lacks proof artifacts |

## Initial bounds and observations

- \(n=1\) is immediate: every vertex's incident edges fit together in one unit
  bin, so giving every edge the sole colour is proper.
- Ngo--Vu prove \(n=2\), so a counterexample cannot occur there.
- At \(n=3\), their published bound is six colours; Chung--Ross predicts five.
- The Wave 2 two-row argument requires \(|L|, |R|\ge3\) in every
  counterexample at \(n\ge2\).
- If all weights are at most \(1/2\), Feige--Singh report that the stronger
  total-weight conjecture is known. A witness must mix weights above and below
  \(1/2\).
- If all weights are strictly above \(1/2\), the conjecture follows from
  König's bipartite edge-colouring theorem. Again, a witness must be mixed.
- A non-bipartite obstruction at \(n=2\) is known: the Petersen graph with all
  weights \(2/3\). It is a mechanism clue, not a valid witness.

## Gap log

1. **Open-status gap:** bibliographic search cannot exclude unpublished work.
2. **Frontier gap:** no authoritative source was found settling the isolated
   five-colour \(n=3\) case.
3. **Search-completeness gap:** the \(n=3\) exact search covers a complete
   simple \(3\times3\) topology frontier plus bounded multigraph samples, but
   there is no theorem placing a minimum counterexample in that frontier.
4. **Certificate gap:** a solver's `unsat` response alone will not be accepted
   as a counterexample certificate.
5. **Mechanism gap:** pairwise conflicts and the \(\{3/5,2/5\}\) alphabet are
   now eliminated. Any counterexample must use overloaded triples or larger
   sets with a richer weight alphabet.

## Retained prompts and outputs

The coordinator/solver prompts and compact results belong in `prompts.md`.
