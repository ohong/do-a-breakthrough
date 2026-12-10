# Alphabet reductions at local bin number three

| Result | Mathematical status | Verification status | Source status | Novelty status |
|---|---|---|---|---|
| Theorem 1 | Constructive argument below | Exact implementation and adversarial/random tests. No formal proof artifact. | Special case of the published divisible-light-rate theorem | Known result. No originality claim for the construction. |
| Theorem 2 and Corollary 2a | Constructive argument below | Exact implementation and tests. No formal proof artifact. | Melen–Turner all-light bound, as reported by Correa–Goemans | Known bound. No originality claim for the criterion. |
| Corollary 2b and table | Consequence of Theorem 2 for every locally feasible profile | Exhaustive exact enumeration for the ten named alphabets | Divisible-light exclusions also follow from Lin et al. | Search reductions. No novelty claim. |

## Theorem 1. One heavy rate and one light rate

Let \(G\) be a finite bipartite multigraph with weights in \(\{a,b\}\), where
\(1/2<a\le1\) and \(0<b\le1/2\). If the incident weights at every vertex
fit in three unit bins, \(G\) admits a weighted five-colouring.

Set \(k=\lfloor1/b\rfloor\) and \(r=\lfloor(1-a)/b\rfloor\). A bin with
a heavy edge takes at most \(r\) light edges. A bin without a heavy edge
takes at most \(k\). Since two heavy edges cannot share a bin, the heavy
degree \(h(v)\) is at most three and the light degree satisfies
\(\ell(v)\le (3-h(v))k+h(v)r\). In particular \(0\le r\le k\).
By König's line-colouring theorem, put the heavy edges in three matchings
and use colours 1, 2 and 3 for them.

**Case A (\(3r\ge k\)).** The light degree is at most \(3k\).
Use König's theorem to decompose the light edges into at most
\(2k+3r\) matchings, padding with empty matchings to reach this count.
Put \(r\) light matchings into each of colours 1, 2 and 3, and \(k\)
into each of colours 4 and 5. Each vertex sees at most \(r\) light
edges in any of the first three colours, which fit alongside even a
heavy edge. The other two colours have load at most \(kb\le1\).

**Case B (\(3r<k\)).** Set \(q=k-3r\). Starting from the light subgraph
\(L_0\), peel one matching in each of \(q\) rounds. Before round
\(j\), the invariant is \(\Delta(L_{j-1})\le d_j=3k-j+1\).
This holds initially by the local bound. Let \(S_j\) be the vertices
of degree \(d_j\) in \(L_{j-1}\). If equality holds, each such vertex
meets every colour class of a proper \(d_j\)-edge-colouring exactly
once, because its \(d_j\) incident edges have distinct colours.
Choose any one class and retain every edge of that class incident
to \(S_j\). This trimming preserves the chosen incidence at each
vertex of \(S_j\). Deleting the trimmed matching reduces every
degree-\(d_j\) vertex by one. All other degrees were at most
\(d_j-1\), so \(\Delta(L_j)\le d_j-1\). When \(S_j\) is empty,
peel the empty matching and the same bound already holds.

Each round has \(d_j\ge2k+3r+1\). A vertex with any heavy edge has
original light degree at most \(2k+r\), so every vertex in \(S_j\) is
heavy-free. The union \(F\) of peeled edges therefore has a heavy-free
endpoint on each edge and has degree \(d_F(v)\le q\) at every vertex.
The remaining light graph has maximum degree at most \(3k-q=2k+3r\).
Colour those remaining edges with the same matching groups as in Case A.

At any heavy-free vertex, any assignment of its peeled edges to
colours 1, 2 and 3 is feasible. Each of these colours can contain at
most \(r+d_F(v)\le r+q=k-2r\le k\) light edges after assignment.
For a peeled edge with two heavy-free endpoints, choose colour 1.
For all other peeled edges the endpoint with heavy edges chooses
independently, as its neighbour accepts any of the three choices.
With one or two heavy edges, that endpoint puts all its peeled edges
into one of the first three colours free of heavy edges, using the
same \(r+q\) bound. With three heavy edges, write \(t_c(w)\le r\)
for the number of remaining light edges at \(w\) given colour \(c\)
for \(c=1,2,3\). The capacities \(r-t_c(w)\) are nonnegative and
\(\sum_{c=1}^3(r-t_c(w))\ge 3r-(\ell(w)-d_F(w))\ge d_F(w)\).
Distribute the peeled edges among those capacities. This agrees with
their other endpoints and finishes the colouring.

When \(r=0\), including \(a=1\) or \(b=1/2\), the first three base
light groups are empty and a heavy-degree-three vertex has no light
edges. At \(3r=k\) Case A applies without peeling. Empty graphs,
empty matchings and equalities at capacity are allowed. Parallel
edges have distinct identities throughout. König's theorem applies
to bipartite multigraphs and gives distinct colours to incident
parallel edges within each proper unweighted edge-colouring.

This is a self-contained constructive proof of a known special case.
Lin, Du, Hu and Xue, *On Rearrangeability of Multirate Clos Networks*,
SIAM J. Comput. 28 (1999), prove the general two-rate (2n-1) theorem
and the (2n-1) theorem for a divisible chain of light rates with
arbitrary heavy rates. [Lin et al.](https://epubs.siam.org/doi/10.1137/S0097539796313921)

Ngo and Vu, SIAM J. Comput. 32 (2003), §§1–2, report Lin et al.'s
divisible-light result and formulate multirate Clos rearrangeability
as weighted edge-colouring of a bipartite multigraph.
[Ngo and Vu](https://www.cse.buffalo.edu/~hungngo/papers/ngo-vu-SICOMP03.pdf#page=2)

The peeling argument uses a common \(r\) both to bound the
original light degree and to assign base light matchings safely.
For \(\{9,7,4\}/12\), a \(9/12\) edge has zero light slots and a
\(7/12\) edge has one. Using \(r_{\min}=0\) would make the residual
capacity argument fail at a vertex with three \(7/12\) edges and
three \(4/12\) edges, which is locally three-packable. Using
\(r_{\max}=1\) for the base groups can overload a \(9/12\) edge.
Lin et al.'s theorem already covers every single-light-rate
(Type II) alphabet, including this one.

## Theorem 2. Block-of-five vertex splitting

For each vertex \(v\), sort its incident weights as
\(x_1\ge x_2\ge\cdots\) and split its incidence list into consecutive
blocks of five. Give each block its own copy of \(v\), on the same
side as \(v\). Each edge retains its identity and connects the
copies that contain its two incidences. The resulting bipartite
multigraph has maximum degree at most five. By König's theorem it
has a proper unweighted five-edge-colouring. Merge all copies of
each original vertex. A colour appears at most once per block,
so at \(v\) its total load is at most the sum of the block maxima,
\(S(v)=x_1+x_6+x_{11}+\cdots\). Take \(S(v)=0\) at isolates.

**Corollary 2a.** Each block maximum after the first is at most
one fifth of the sum of itself and the four weights immediately
before it. Those ranges are disjoint and omit \(x_1\).
For weights at most \(1/2\) and incident totals at most three,
\[
 S(v)\le x_1+(\sum_i x_i-x_1)/5
       \le (4/5)(1/2)+3/5=1.
\]
With block size \(m=2n-1\) and total weight at most \(n\), the same
argument gives \((1-1/m)/2+n/m=1\), including \(n=1\).
See the Melen–Turner (1989) bound reported in
[Correa–Goemans (2007), §1.3](https://math.mit.edu/~goemans/PAPERS/CorreaGoemans-2007-SICOMP.pdf#page=5).

**Corollary 2b.** If every locally three-packable profile over a
finite alphabet has \(S\le1\), every locally three-packable graph
over that alphabet admits a weighted five-colouring. By contraposition
every \(n=3\) counterexample has a vertex with \(S>1\), regardless
of minimality. This filter applies to the five-colour search.

## Exact alphabet screen

Counts include the empty profile. A profile records multiplicities
in descending weight order. Summing unordered triples of legal
one-bin profiles, including the empty bin, covers every possible
three-bin packing. The screener deduplicates these sums before
evaluating \(S\). Divisibility means that each smaller light rate
divides the next larger light rate with an integer quotient.

| ID | Alphabet | Profiles | Max \(S\) | Min degree with \(S>1\) | Elimination |
|---|---|---:|---:|---:|---|
| A1 | \(\{2/3,2/5,1/3\}\) | 78 | 1 | — | Block of five |
| A2 | \(\{7,5,4\}/12\) | 92 | 1 | — | Block of five |
| A3 | \(\{4,3,2\}/7\) | 102 | 1 | — | Block of five |
| A4 | \(\{5,3,2\}/8\) | 130 | 1 | — | Block of five |
| A5 | \(\{7,4,3\}/10\) | 88 | 1 | — | Block of five |
| B1 | \(\{9,7,4\}/12\) | 50 | \(13/12\) | 6 | Divisible light |
| B2 | \(\{4,3,1\}/5\) | 90 | \(6/5\) | 11 | Divisible light |
| B3 | \(\{15,12,8\}/20\) | 40 | 1 | — | Both |
| F1 | \(\{9,6,4\}/12\) | 64 | \(13/12\) | 6 | Survives |
| F2 | \(\{13,7,3\}/16\) | 122 | \(19/16\) | 11 | Survives |

For F1, profile \((1,2,3)\) packs in bins \((9),(6,6),(4,4,4)\)
in twelfths. For F2, profile \((1,0,10)\) packs in bins
\((13,3),(3,3,3,3,3),(3,3,3,3)\) in sixteenths. Both reach
the corresponding maximum at the minimum violating degree. F2
permits a heavy edge and the smallest light edge to fill a bin.
The table identifies alphabets that survive these two screens.
It supplies no five-colour obstruction.

Reproduce the table with [the exact screener](../code/screen_alphabets.py)
using --mode controls. The scan uses a shared denominator for each
alphabet, deduplicates equal alphabets across denominators, and groups
survivors by their full one-bin count-vector families.
