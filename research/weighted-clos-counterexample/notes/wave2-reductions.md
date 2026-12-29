# Wave 2 reductions at local bin number three

| Claim | Mathematical status | Verification | Source | Novelty |
|---|---|---|---|---|
| Two vertices on one side suffice for the \(2n-1\) bound | General constructive argument below | Exact rational construction tests. Formal proof artifact pending. | Direct argument under the project contract | Unassessed |
| G2 and F1 admit five colours | Split-and-greedy argument and finite local inequalities | Independent enumeration and exact construction tests | Adapts Feige–Singh §2, Fig. 1 | Unassessed |
| Identical one-bin families transfer feasibility | Count-vector argument below | Independent exact comparisons on every certified transfer | Direct consequence of the definitions. Divisible-light seed justified by Lin et al. | Unassessed |
| Wave 2 catalog | Finite screening under the declared bounds | Independent certificate replay and Wave 1 regression | Catalog and replay suite | Search reduction |

## Theorem 1. Two vertices on one side

Let \(n\ge1\). Assume each vertex in a finite bipartite multigraph with
left side \(\{u_1,u_2\}\) packs into at most \(n\) unit bins. Weights
may be arbitrary reals in \([0,1]\). Fix any such packings \(A_1,\ldots,A_n\)
at \(u_1\) and \(B_1,\ldots,B_n\) at \(u_2\), padding with empty
bins. Write \(a_{ij}\) and \(b_{kj}\) for the respective bin weights
in column \(v_j\).

Call \(B_k\) absorbable if every column \(j\) has some \(i\) with
\(a_{ij}+b_{kj}\le1\). Define absorbability of \(A_i\) symmetrically.
For an absorbable \(B_k\), give \(A_i\) colour \(i\). For each column
\(j\), give all edges of \(B_k\) ending there one compatible colour.
At \(u_2\), each such colour receives a subset of one unit bin. At
\(v_j\), its load is \(a_{ij}+b_{kj}\) or \(a_{ij}\). Give the other
\(n-1\) B bins distinct fresh colours. Each of those colours carries
at most one unit in total. An absorbable A bin gives the same construction
with the two rows exchanged. Each edge retains its identity and gets
one global colour.

Suppose neither row has an absorbable bin. Choose a failing column
\(j_i\) for each \(A_i\), so \(a_{ij_i}+b_{kj_i}>1\) for every \(k\).
Choose a failing column \(\ell_k\) for each \(B_k\), so
\(a_{i\ell_k}+b_{k\ell_k}>1\) for every \(i\). For any \(i,k\) with
\(j_i\ne\ell_k\), adding the two inequalities uses disjoint columns
in both bins. Nonnegative weights then give
\(w(A_i)+w(B_k)>2\), contrary to their unit capacities. Thus every
\(j_i\) equals every \(\ell_k\), with common column \(j\). Summing
\(a_{ij}+b_{ij}>1\) over the \(n\) pairs gives weight greater than
\(n\) at \(v_j\), contrary to its local packing. This also covers
\(n=1\). If there are no columns, absorbability holds vacuously.

Pad a side of size zero or one with isolates and exchange sides as
needed. Every counterexample at any \(n\ge2\), including \(n=3\),
requires \(|L|,|R|\ge3\). The argument uses only the total-weight
bound at the column vertices.

## Theorem 2. Split and greedy reinsertion

Write \(S_s(v)=x_1+x_{s+1}+x_{2s+1}+\cdots\) for the sum of block
maxima of the decreasing incident-weight list. Split each vertex
with \(S_4(v)\le1\) into consecutive blocks of four. Keep the other
vertices intact. In the resulting bipartite multigraph, traverse edges
in decreasing weight order and accept an edge into \(F\) when both
current \(F\)-degrees are below five. Use a proper five-edge-colouring
of \(F\) by König's theorem. Reinsert rejected edges, maintaining
capacity at intact vertices and distinct colours within every split
copy. On merging copies, each colour at a split vertex uses at most
one edge per block, with total at most \(S_4(v)\).
[Feige and Singh, §2 and Fig. 1](https://www.microsoft.com/en-us/research/wp-content/uploads/2008/09/edgecoloring.pdf#page=5)

A rejected edge of weight \(r\) has an intact endpoint with five
accepted edges of weight at least \(r\). A split copy has degree
at most four. The five accepted edges at the intact endpoint occupy
distinct colours. Other incident edges may already be coloured, even
if they were rejected earlier at their opposite endpoints.

For G2, use capacity 12 and rates \((9,7,6,4)\). The table lists every
intact, locally three-packable profile of degree at least six. Bin entries
are weights in twelfths. Each row has only \(4\) as a possible rejected
rate.

| Profile | Three bins | \(S_4\) | Saturated blocked colours at most |
|---|---|---:|---:|
| \((1,0,0,5)\) | \((9),(4,4,4),(4,4)\) | 13 | 1 |
| \((1,0,0,6)\) | \((9),(4,4,4),(4,4,4)\) | 13 | 1 |
| \((1,0,1,4)\) | \((9),(6,4),(4,4,4)\) | 13 | 1 |
| \((1,0,2,3)\) | \((9),(6,6),(4,4,4)\) | 13 | 1 |
| \((1,1,0,4)\) | \((9),(7,4),(4,4,4)\) | 13 | 1 |
| \((0,1,4,1)\) | \((7,4),(6,6),(6,6)\) | 13 | 0 |

To exhaust the table, degree above nine exceeds total capacity.
Degree nine forces nine fours, with \(S_4=12\). In degrees six to eight,
\(S_4=x_1+x_5\). A nine forces a singleton bin and there can be only one
nine, since two leave room for at most three other edges. The two
remaining bins must contain at least five edges. A triple can only be
\((4,4,4)\). Its companion is another such triple or one of
\((4,4),(6,4),(6,6),(7,4)\). Without a nine, intactness requires
\(x_1=7\) and \(x_5\ge6\). Two sevens would occupy separate bins
and leave room for only two more edges of weight at least six. One seven
and four sixes leave room for exactly one additional four by total
capacity and the degree premise.

At degree six, the five other edges occupy distinct colours, and only
a nine blocks insertion of a four. In the degree-seven row, there is
at most one extra edge already coloured. Two fours sum to eight, which
admits a third four exactly. A nine can only stand alone, so at most
one colour blocks. At the opposite endpoint, a split copy has at
most three other edges. At an intact vertex, four blocking colours
consume strictly more than \(4\cdot8\) units, which together with
the current edge would exceed 36. Therefore at most \(1+3=4\)
colours are unavailable. The argument repeats until every edge is
coloured. F1 uses the G2 subset \(\{9,6,4\}/12\) and inherits the
bound. Heavy isolation alone remains unproved for arbitrary light
alphabets. This argument uses the complete local profile table.

### General integer certificate

Scale the alphabet to integer rates and capacity \(C\). A possible
rejected rate \(r\) must occur in some intact profile with at least
six rates at least \(r\), including the rejected edge itself.
For each such profile, remove one \(r\) and select any five remaining
rates at least \(r\) as the accepted edges. Start with those rates in
five separate colours. For each other rate, keep it pending or place it
in any colour that fits. Sort colour loads to identify permutations.
Induction over these decisions covers every locally feasible partial
colouring with these accepted edges, even if some of the enumerated
states are unreachable in a real graph. The maximum number of loads
at least \(C-r+1\) is the bound \(B_{\mathrm{sat}}(r)\). Assigning
only the five heaviest edges to the initial colours could omit valid
states because an earlier edge can have been rejected at its other
endpoint. An aggregate-load bound on both endpoints would discard
the five separate accepted colours and is too weak for G2.

At the opposite intact endpoint, \(m\) blocking colours consume at
least \(m(C-r+1)\) of the incident total minus \(r\).
The bound \(B_{\mathrm{opp}}(r)\) is the maximum of three and that
integer quotient over all intact profiles, including degrees below
six. Profiles without \(r\) can only enlarge the maximum. A split
copy contributes at most three unavailable colours. The checker
certifies only when every rate satisfies
\(B_{\mathrm{sat}}(r)+B_{\mathrm{opp}}(r)\le4\). With zero possible
rejected rates the condition holds vacuously.

## Theorem 3. One-bin equivalence

Order the distinct rates in each alphabet and pair rates by coordinate.
If the complete sets of count vectors that fit in one bin are equal,
relabel every edge by its paired rate. A partition into local bins fits
exactly when each bin's count vector belongs to the common set. Hence
local three-bin feasibility agrees in both directions, including empty
bins and equality at capacity. Every edge assignment to any fixed
number of global colours also has the same validity because the
incident edges of each colour at each vertex form one candidate bin.
This establishes transfer across an entire family, with parallel edges
retaining their identities.

The divisible-light certificate compares complete one-bin sets with
a same-size representative on the mixed common-denominator grid
through 16. Adjacent light rates in that representative have integer
quotients. This includes mixed two-rate seeds when the compared
alphabets both have two coordinates. Crossing alphabet sizes would
require a separate argument. [Lin et al., SIAM J. Comput. 28 (1999)](https://epubs.siam.org/doi/10.1137/S0097539796313921)

| Wave 1 family representative | Alphabets | Wave 2 result |
|---|---:|---|
| \(\{1,1/2,1/3\}\), including F1 | 42 | Split and greedy |
| \(\{1,4/11,3/11\}\) | 7 | Split and greedy |
| \(\{1,1/3,4/15\}\) | 4 | Split and greedy |
| \(\{1,5/12,1/4\}\) | 10 | Equivalent to \(\{1,1/2,1/4\}\), divisible light |
| Remaining | 195 | 84 families survive the applied screens |

The named targets are ranked by minimum degree violating the block-of-five
bound. That degree is a necessary search filter for a counterexample.

| Rank | Named alphabet | Minimum violating degree | Maximum \(S_5\) | Result |
|---|---|---:|---:|---|
| 1 | \(\{11,5,4\}/15\) and \(\{11,8,5,4\}/15\) | 6 | \(16/15\) | Survive |
| 2 | \(\{13,7,3\}/16\) and \(\{13,9,7,3\}/16\) | 11 | \(19/16\) | Survive |
| Excluded | \(\{10,7,5,3\}/14\) and \(\{7,5,4,3\}/10\) | — | \(1\) | Block of five |

Only the named four-rate controls receive Wave 2 certificates in
the four-rate catalog. Its denominator-12 scan applies the original
block-of-five and divisible-light screens. A surviving family remains
eligible for search. No finite normal form for arbitrary-weight
counterexamples has been established.

[Catalog manifest](../results/2026-12-09-wave2-screening/manifest.md)
