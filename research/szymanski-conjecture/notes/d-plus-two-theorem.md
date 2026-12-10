# Single-(d+2)-cycle theorem

**Statement.** For every integer \(d\ge 2\), a permutation whose only
nontrivial cycle has length \(d+2\) admits a routing by pairwise
directed-arc-disjoint paths in the bidirected cube \(Q_d\). For \(d=1\) the
statement is vacuous. Each undirected cube edge has two opposite arcs.
Paths may share vertices. Fixed points use length-zero paths.

This is a proper subclass of Szymanski's Conjecture. Multi-cycle routing and
the full conjecture remain open in this record. Novelty status is
`no-prior-art-checked`. The result requires expert review.

## Lemma 1. Some consecutive pair has a short induced avoiding path

Fix \(d\ge3\) and a cyclic order of \(d+2\) distinct terminals. We seek a
path of length at most \(d+1\) between consecutive terminals that avoids
all other terminals. A shortest such path is induced, since a chord would
shorten it without introducing a forbidden vertex.

Let \(u,v\) have Hamming distance \(L\ge2\). After translating by XOR with
\(u\), view \(u\) as the empty set and \(v\) as the set \(D\) of \(L\)
differing coordinates. For any circular order of \(D\), start at each
coordinate and flip the coordinates in that circular order. This gives
\(L\) geodesics. Their interior vertices are nonempty proper circular
blocks. For each block size \(1\le k<L\), the starting coordinate is
determined by the block, since its predecessor is the unique outside
coordinate immediately before the block. The \(L\) blocks of that size
are distinct. Different sizes have different Hamming weight. Thus these
geodesics meet only at their ends.

For each coordinate \(j\) outside \(D\), form one more path by flipping
\(j\), taking any geodesic through the coordinates in \(D\), and flipping
\(j\) back. The interior stays in a layer with outside-coordinate set
\(\{j\}\). These layers are mutually disjoint and disjoint from the original
geodesic interiors. If there is a detour layer then \(L\le d-1\), so its
path length \(L+2\) is at most \(d+1\). The original geodesics have length
\(L\le d\).

Suppose a third vertex \(w\) is adjacent to neither endpoint and is distinct
from both. All \(d\) paths can avoid \(w\) simultaneously:

- If \(w\) has no outside coordinate, its subset of \(D\) has size
  \(2\le k\le L-2\), since sizes \(0,L\) are the endpoints and sizes
  \(1,L-1\) are their neighbors. For \(L=2,3\) this case is empty. In a
  uniformly random coordinate order, the expected number of size-\(k\)
  circular blocks equal to that subset is \(L/\binom{L}{k}\), by symmetry
  at each starting position. For \(L\ge4\) the binomial coefficients in
  that range are at least \(\binom{L}{2}>L\), by symmetry and the ratio
  of consecutive coefficients. The expectation is less than one, so some
  order has zero such blocks. For \(L=4\) the ratio is \(4/6\). Every
  detour layer already avoids \(w\).
- If \(w\) has exactly one outside coordinate \(j\), only the detour in
  layer \(\{j\}\) can hit it. Inside that layer its subset of \(D\) is
  nonempty and proper. The empty and full subsets would make \(w\) a
  neighbor of \(u\) and \(v\), respectively. Start the layer geodesic by
  flipping a coordinate of \(D\) outside the subset. Every subsequent
  prefix contains that coordinate, so the geodesic avoids the subset.
  This works for every \(L\ge2\), including \(L=2,3\).
- If \(w\) has at least two outside coordinates, it belongs to none of the
  layers used by the paths, for every \(L\ge2\).

An adjacent consecutive pair already has its edge as the required path.
For a nonadjacent consecutive pair with a common nonneighbor among the
other terminals, the preceding construction gives \(d\) internally
vertex-disjoint paths avoiding that terminal. The remaining \(d-1\)
terminals can block at most \(d-1\) of them.

If every consecutive pair failed, all consecutive pairs would be
nonadjacent and every other terminal would neighbor at least one of the
pair's endpoints. With indices taken modulo \(d+2\), apply this to
\((x_i,x_{i+1})\) and \(x_{i+2}\). Since \(x_{i+2}\) is nonadjacent to
\(x_{i+1}\), we obtain \(x_i\sim x_{i+2}\) for every \(i\). Cube edges
flip parity (Hamming weight modulo two). If every consecutive pair had
opposite parity, \(x_i\) and \(x_{i+2}\) would have equal parity, contrary
to that edge. Choose a consecutive equal-parity pair \((x_i,x_{i+1})\).
Two of the skip edges give \(x_{i+4}\) the parity of \(x_i\). Since the
order contains at least five terminals, \(x_{i+4}\) is distinct from both
endpoints. It neighbors neither, a contradiction. Rotate to the successful
pair and choose a shortest avoiding path \(Q\).

## Lemma 2. Edge-disjoint branches give an arc-disjoint routing

Let \(Q\) be an avoiding path from \(x_1\) to \(x_2\), and put
\(r=x_{d+2}\). Suppose there are \(d\) pairwise edge-disjoint paths in
\(Q_d-E(Q)\) from \(r\), one to each of \(x_3,\ldots,x_{d+1}\) and one
to \(V(Q)\). Write \(R_j\) for the branch to \(x_j\). Truncate the branch
to \(V(Q)\) at its first vertex \(z\) on \(Q\), and write \(R_Q\) for
that prefix. The branches may share vertices.

| Transition | Directed walk |
|---|---|
| \(r\to x_1\) | \(R_Q\) forward, then \(Q\) from \(z\) back to \(x_1\) |
| \(x_1\to x_2\) | \(Q\) forward |
| \(x_2\to x_3\) | \(Q\) from \(x_2\) back to \(z\), \(R_Q\) backward, then \(R_3\) forward |
| \(x_j\to x_{j+1}\), \(3\le j\le d\) | \(R_j\) backward, then \(R_{j+1}\) forward |
| \(x_{d+1}\to r\) | \(R_{d+1}\) backward |

Their concatenation is a closed Eulerian tour of the support with both
orientations of each edge. Each branch is used once forward and once
backward, and the two backward segments of \(Q\) partition its edges.
All supporting edge sets are disjoint. Whenever a walk repeats a vertex,
delete the segment between the two occurrences. This preserves its
endpoints and uses only its original arcs. Iterating gives simple paths
without new arc conflicts (Claim T1 of the research record). Give each
fixed point its path consisting of that vertex alone.

## Lemma 3. Residual edge cuts and integral flow

For any \(k\)-vertex set \(S\) of \(Q_d\), its internal edge count is at
most \(\tfrac12 k\log_2 k\), with \(0\log_2 0=0\). Induct on \(d\), starting
with the single vertex of \(Q_0\). Split on one coordinate. If the halves
contain \(a\le b\) vertices of \(S\), at most \(a\) edges of the coordinate
matching are internal. With \(k=a+b>0\) and \(p=a/k\), the induction bound
plus \(a\) is at most \(\tfrac12 k\log_2 k\) exactly when
\(-p\log_2 p-(1-p)\log_2(1-p)\ge2p\). The left side is concave (its
second derivative is negative in the interior), with values 0 at 0 and
1 at \(1/2\). On \([0,1/2]\) it lies above the chord \(2p\). The empty
set has no internal edges. Summing the degrees of \(S\) now yields
\[
|\partial_{Q_d}S|\ge k(d-\log_2 k).
\]

Consider an induced path \(Q\) of length at most \(d+1\) and a cut
separating two vertices outside \(Q\). Use the smaller side \(S\), of
size \(k\le 2^{d-1}\). Both sides contain an outside vertex.

- For \(k=1\), the singleton is outside \(Q\). Its \(d\) edges survive.
- For \(k=2\) with adjacent vertices the original cut size is \(2d-2\).
  For nonadjacent vertices it is \(2d\). At least one of the two vertices
  lies outside \(Q\), so at most two deleted edges enter the cut from the
  other vertex. Both cases leave at least \(d\) edges for \(d\ge5\).
- For \(3\le k\le2^{d-1}\), concavity of \(k(d-\log_2 k)\) bounds its
  minimum by the smaller endpoint value. Taking ceilings gives at least
  \(\min(3d-4,2^{d-1})\), since \(3\log_2 3<5\). For \(d\ge5\) both
  terms are at least \(2d+1\). This holds at five and persists under
  incrementing \(d\). Deleting at most \(d+1\) edges leaves at least \(d\).

**Flow step (also used in \(Q_4\)).** Assume every residual cut separating
outside vertices has at least \(d\) edges. Give each orientation of every
residual edge unit capacity. Add a vertex \(q^*\) reached by a unit arc
from each vertex of \(Q\). Add a sink \(t\) with one incoming unit arc
from each of \(x_3,\ldots,x_{d+1},q^*\). For an \(r\)-to-\(t\) cut, the
source side contains \(r\), which lies outside \(Q\). If any ordinary
target lies across the cut, the residual cube alone gives capacity at
least \(d\). Otherwise the ordinary target arcs contribute \(d-1\). If
\(q^*\) is on the source side, its sink arc contributes one. If it is on
the sink side and any path vertex is on the source side, that vertex's
arc to \(q^*\) contributes one. In the remaining case all path vertices
are across the cut. If any outside vertex is also across, use the assumed
cut bound. Otherwise the cut separates \(V(Q)\) from its complement.
An induced path gives each of its vertices at most two neighbors on the
path, so at least one surviving edge crosses this cut for \(d\ge4\).

Integral max-flow min-cut gives a flow of value \(d\). In this finite
unit-capacity network it follows directly by augmenting an integer flow
from zero along residual paths: each augmentation increases its value by
an integer, and when no path remains, the reachable side has all forward
cut arcs saturated and all backward cut arcs empty. That cut's capacity
equals the flow value. There are only \(d\) sink arcs, so all are saturated
at value \(d\). Cancel any pair of opposing uses of a cube edge. This
preserves flow conservation and the value. Repeatedly extract a simple
positive-flow source-to-sink path and subtract one unit. Such a path
exists whenever the remaining value is positive, by flow conservation
on the vertices reachable from the source along positive-flow arcs.
Discard any circulation left over. The distinct incoming sink arcs
identify the branches, which are edge-disjoint after cancellation.
Suppress the auxiliary vertices and truncate the branch to \(Q\) as in
Lemma 2.

## Prescribed-pair failure in \(Q_3\)

For cyclic order \((2,4,6,0,1)\) and prescribed pair \((2,4)\), the
available vertices induce the chain \((2,3,7,5,4)\), so it is the unique
avoiding path. Deleting its edges leaves only \(1-0\) crossing the cut
with side \(\{1,3,5\}\). The root \(1\) lies on that side and both branch
targets \(6,0\) lie across it. Two edge-disjoint branches to those targets
are impossible. Rotation is essential for the paired-branch criterion.

## Base cases and verification map

- **\(Q_2\).** XOR translation puts the first terminal at zero. The two
  vertex orders beginning with an edge, up to interchanging coordinates,
  are \((0,1,3,2)\) and \((0,1,2,3)\). The first uses its four edges.
  For the second use \((0,1),(1,0,2),(2,3),(3,2,0)\). An order beginning
  with the diagonal rotates and translates to one beginning with an edge.
  The saved certificates give direct routes for all six orders beginning
  at zero, and the audit checks all six.
- **\(Q_3\).** XOR translation puts the first terminal at zero, leaving
  \(7\cdot6\cdot5\cdot4=840\) orders and covering 6,720 ordered tuples.
  For each of the five rotations, the builder tests induced avoiding
  paths against exact auxiliary-network cuts and a separate augmenting-path
  algorithm. The independent audit reconstructs the population and cut
  predicate, checks each saved directed routing, and confirms the
  histogram of 60 orders with three successful rotations, 180 with four,
  and 600 with five. It separately checks the prescribed-pair failure.
- **\(Q_4\).** After translation, any short induced path in Lemma 1 starts
  at zero. The builder enumerates all 160 such paths of positive length at
  most five. It computes the exact minimum residual cut separating outside
  vertices for each path and independently runs augmenting-path flow for
  every unordered outside-vertex pair. The path counts by length are
  \(4,12,24,48,72\). The pair count is
  \(4\binom{14}{2}+12\binom{13}{2}+24\binom{12}{2}
    +48\binom{11}{2}+72\binom{10}{2}=8764\).
  The audit reconstructs the paths and enumerates all relevant cuts
  independently. Each minimum is at least four, so Lemmas 1, 2 and the
  flow step apply to every six-cycle.
- **\(d\ge5\).** Lemma 1 supplies the avoiding path. Lemma 3 supplies the
  branches, and Lemma 2 supplies the routing. The seeded \(Q_4,Q_5,Q_6\)
  stress runs separately exercise the builder on 145 cases per dimension.

The finite certificates and reproduction commands are in
[`results/2026-12-09-d-plus-two/`](../results/2026-12-09-d-plus-two/manifest.md).
The standalone standard-library audit recomputes the finite checks. The
lemmas above are mathematical arguments and have no proof-assistant
formalization.
