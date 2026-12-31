# Szymanski's Conjecture research record

Status: **blocked research handoff, not a solution**

The initial search and audit ran on 2026-07-23. The [handoff](handoff.md)
incorporates the follow-up results from 2026-12-09.

This record studies the surviving rearrangeability conjecture for the
bidirected hypercube: every permutation of the vertices should admit
pairwise directed-arc-disjoint routes. It does **not** study the stronger
shortest-path variant, which has counterexamples.

No proof of the full conjecture, counterexample, or novelty claim was
obtained. The project instead fixes the target, records bounded computation,
proves several audited proper subclasses and necessary conditions, and
records the exact points where the arguments stop.

## Target and status

The normalized target is stated in `contract.md`. The literature record in
`notes/source-status.md` supports the following cautious status: Szymanski
proved dimensions through 3; Baudon--Fertin--Havel proved dimension 4; the
arbitrary-path statement remains listed as open from dimension 5 onward.
The original 1989 full text was not retrievable in this run, and the later
literature search was targeted rather than exhaustive. Those limitations rule
out a novelty certification.

## What survived hostile review

- Exact computation found routings for all 84 bounded test instances. The
  original Z3 batch was honestly `83 SAT / 1 unknown`; an independently
  verified shortest-path certificate subsequently settled that one instance.
- Every ordinary directed vertex-cut condition is automatic for a permutation
  demand in a bidirected cube, but integral cut sufficiency remains exactly
  the missing theorem-strength step.
- Every permutation with
  \(\Delta=d2^d-\sum_x h(x,\sigma(x))\le8\) is shortest-path routable via a
  self-contained skew-product proof and 842 independently verified
  \(Q_1\)–\(Q_4\) orbit certificates (`notes/slack-eight.md`), extending the
  earlier \(\Delta\le6\) theorem (`notes/slack-six.md`) and removing its
  external low-dimensional dependency. The next uncovered slack value is
  \(\Delta=10\).
- A weighted directed-metric violation is an exact certificate of fractional
  (hence integral) infeasibility; proving every such inequality would establish
  only fractional routability, not the required integral packing.
- Several restricted induction architectures are explicitly refuted without
  refuting the conjecture. The July argument covers a single nontrivial cycle
  of length \(2\le k\le d+1\). The [December follow-up](notes/d-plus-two-theorem.md)
  covers \(k=d+2\) for \(d\ge2\). Expert review is pending.

See `ledger.md` for the claim-by-claim audit status and `handoff.md` for the
next bounded targets.

## Files

- `contract.md`: exact completion criteria and adopted conventions.
- `notes/source-status.md`: sources, status, and literature caveats.
- `ledger.md`: audited claims, repairs, refuted methods, and blockers.
- `notes/B-computation.md`: exact encodings, results, and independent audit.
- `notes/slack-six.md`, `notes/slack-six-audit.md`: the \(\Delta\le6\)
  theorem, finite regression evidence, and hostile review.
- `notes/d-plus-two-theorem.md`: self-contained proof and verified \(Q_2\)–\(Q_4\)
  base certificates for every single \((d+2)\)-cycle (\(d\ge2\); proper subclass).
- `notes/d-plus-two-probe.md`: historical July 2026 probe (superseded by
  `notes/d-plus-two-theorem.md`; preserves the refuted one-bridge split).
- `notes/solver-theory.md`, `notes/solver-structural.md`: full derivations.
- `notes/theory-audit.md`, `notes/structural-audit.md`,
  `notes/computational-audit.md`: hostile reviews.
- [Routing checker](code/README.md) and [re-entry commands](handoff.md#re-entry-commands)
  for the solvers and independent validators.
- `results/`: immutable experiment inputs, witnesses, and audit certificates.
- `handoff.md`: honest blocked handoff and next frontiers.
