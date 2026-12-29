# Blocked handoff: Szymanski's Conjecture

Integration date: 2026-12-09

## Outcome

This run did **not** solve Szymanski’s Conjecture. No counterexample, complete
proof, or novelty claim is justified. The honest conclusion is that the
arbitrary-path, directed-arc-disjoint permutation-routing problem remains
open from dimension 5 onward, subject to the targeted-search caveat in
`notes/source-status.md`.

The target is fixed in `contract.md`. Do not accidentally substitute the
shortest-path strengthening, which is already false, or a non-bijective
2-to-1 request, which is a different problem.

## Audited progress

1. `notes/B-computation.md` and `notes/computational-audit.md` establish that
   all 84 experiment instances are routable. Preserve the distinction between
   the original batch (`83 SAT / 1 unknown`) and the later independent
   shortest-path witness that settles the sole unknown. Of these instances,
   eight are unrestricted Q5 candidates.
2. `notes/solver-structural.md` and `notes/structural-audit.md` prove the
   automatic directed-cut condition, slack conservation, and shortest routing
   for all \(\Delta\le4\) permutations. The metric LP is an exact fractional
   obstruction mechanism, not an integral proof method.
3. `notes/solver-theory.md` and `notes/theory-audit.md` validate the
   single-cycle theorem for \(2\le k\le d+1\), after strengthening the
   hub-fan intersection hypothesis. They also give explicit counterexamples
   to several restricted induction architectures, not to the conjecture.
4. `notes/slack-six.md` and `notes/slack-six-audit.md` prove that every
   permutation with \(\Delta\le6\) has a shortest routing. The mathematical
   proof passed hostile review, but its strong \(Q_p\), \(p\le3\), dependency
   is reported in Baudon--Fertin--Havel (2001); the original Szymanski (1989)
   proof was not retrieved. It is therefore source-pending under the strict
   primary-source contract, and no novelty claim is made.

5. [Slack eight](notes/slack-eight.md) proves directed-arc-disjoint shortest
   routing for every \(\sigma=A_d\circ\tau\) with \(\Delta(\tau)\le8\).
   The proof reduces to 842 certified local orbits in dimensions 1–4 and
   uses an independent stdlib-only audit. The finite certificate proof
   removes the external low-dimensional dependency for this class.

## Repairs that must be retained

- In the path-order cycle criterion, reverse the relevant terminal subpath,
  not necessarily the whole ambient path.
- In the hub-fan criterion, supporting paths must pairwise intersect only at
  the hub.
- Tail-switched walks must be reduced to paths by cycle deletion before being
  called paths.
- Do not claim universal Beneš/cycle-flip satisfiability or sufficiency of a
  connected tail-switch intersection graph.
- Do not treat a solver timeout, metric-sampling failure, or finite SAT batch
  as a proof of infeasibility or a proof of the conjecture.

## Exact blockers

- Integral cut sufficiency for these demands is equivalent in force to the
  conjecture.
- Universal fractional feasibility and fractional-to-integral rounding are
  separate unproved steps.
- Constructing and packing arbitrary ordered trails for multiple cycles is
  theorem-strength.
- Naive factor composition can reuse directed arcs, already on Q1.
- The next uncovered slack is \(\Delta=10\). Coordinate balance allows
  five active coordinates at that displacement.

## Single-(d+2)-cycle result

`notes/d-plus-two-theorem.md` gives the argument for all dimensions and maps
the independently checked base cases to the saved evidence. The prescribed-pair
Q3 obstruction from the follow-up is retained as a regression. Rotation is
sufficient for the construction. Novelty status is `no-prior-art-checked` and
the argument requires expert review.

## Re-entry commands

After [setting up Python and Z3](code/README.md#setup), run these checks
from the repository root. They read the saved evidence and write new audit
reports to the temporary directory printed below.

```sh
(
  set -e
  cd research/szymanski-conjecture/code
  work=$(mktemp -d "${TMPDIR:-/tmp}/audit.XXXXXX")
  echo "$work"
  batch=../results/2026-07-23-exact-routing
  six=../results/2026-07-23-slack-six
  python3 -B -m unittest -v test_routing.py
  python3 -B independent_verify.py certificates "$batch" \
    --require-calibration-batch \
    --require-shortest-witness audit-q5-high-distance-random-a-shortest-path-search-240s.json \
    --output "$work/certificates.json"
  cmp "$batch/audit-certificate-verification.json" "$work/certificates.json"
  python3 -B audit_structural.py
  python3 -B audit_slack_six.py "$six/exhaustive-and-lifts.json" \
    --output "$work/slack-six.json"
  cmp "$six/independent-audit.json" "$work/slack-six.json"
)
```

Both `cmp` commands should be silent. The calibration check matches case names,
permutations and modes against all 84 original inputs. It covers every
permutation of Q1 and Q2 in both modes, the six recorded inputs each for Q3
and Q4 in both modes, and the eight unrestricted Q5 inputs. The first report
counts the 83 original SAT certificates. The verifier checks the separate Q5
witness without changing those counts. The slack-six audit checks 961 certificates.

Git tracks the saved evidence and ignores new research files by default.
The [repository replay](../../README.md#replay-the-saved-studies) also checks
the December follow-ups and the other studies’ controls.
