# Shortest routing at total displacement at most eight

**Theorem (finite certificate proof).** Let \(d\ge1\), let \(Q_d\) be the
bidirected binary cube, and let \(A_d\) complement all coordinates. For every
permutation \(\tau\) of \(Q_d\) with
\(\Delta(\tau)=\sum_{x\in Q_d}h(x,\tau(x))\le8\), the permutation
\(\sigma=A_d\circ\tau\) has pairwise directed-arc-disjoint shortest paths.
Here \(h\) is Hamming distance. A fixed point uses the length-zero path,
represented by a list containing its single vertex.

## Reduction to at most four active coordinates

In coordinate \(i\), let \(u_i\) count \(0\to1\) changes by \(\tau\) and let
\(v_i\) count \(1\to0\) changes. The source and target lists have the same
number of ones, since \(\tau\) is bijective. Thus \(u_i=v_i\), and the
coordinate contributes \(\delta_i=2u_i\) to \(\Delta(\tau)\). Every changed
coordinate contributes at least two. Therefore the set \(J\) of changed
coordinates has size \(p\le4\).

Reorder coordinates so \(J\) comes first. Write \(Q_d=Q_p\times Q_q\), with
\(q=d-p\). The second component is fixed by \(\tau\), so
\(\tau(x,z)=(\tau_z(x),z)\). Each \(\tau_z\) is a permutation by injectivity
and finiteness. Hamming distance splits across the two coordinate sets, giving

\[
\Delta(\tau)=\sum_{z\in Q_q}\sum_{x\in Q_p}h(x,\tau_z(x))
            =\sum_{z\in Q_q}\Delta(\tau_z).
\]

Each summand is nonnegative, so **every** fiber has displacement at most eight.
Its changed coordinates can be any subset of \(J\), including the empty set.
The routing demand is
\(\sigma(x,z)=((A_p\circ\tau_z)(x),A_q(z))\).

## Skew-product routing

Let \(\alpha_z\) be a routable permutation on \(Q_p\) for each \(z\in Q_q\).
Let \(\beta\) be a routable permutation on \(Q_q\). To route
\((x,z)\mapsto(\alpha_z(x),\beta(z))\), first follow the path
\(x\to\alpha_z(x)\) in the fiber at \(z\). At each first-coordinate vertex
\(y\), exactly one commodity from each \(z\) arrives at \((y,z)\), because
\(\alpha_z\) is bijective. Extend that path by the route \(z\to\beta(z)\)
in the fiber at \(y\). Within each phase, different fibers use disjoint arcs
and each fiber uses its local arc-disjoint routing. The phases use disjoint
coordinate directions. For a single commodity, the two fibers intersect
exactly at \((\alpha_z(x),z)\). Concatenating the two simple paths at that
vertex therefore gives a simple path. If both local paths are shortest, their
lengths add to the Hamming distance in the product.

Use \(\beta=A_q\), flipping the \(q\) coordinates in the same fixed order
for each source. Before each flip, the current vertices form a translation
of the source list, so each directed arc in that coordinate is used once.
The length is \(q\), the distance to the complement. The cube \(Q_0\) has
one vertex, and its identity and complement both have the length-zero
routing. Thus \(p=0\) needs only the second phase and \(q=0\) needs only the
first. An ambient fixed point requires both local endpoints to be fixed.
Concatenating their length-zero paths gives the ambient length-zero path.

## Finite certificate coverage

The full cube automorphism group \(G_p\) consists of translations and
coordinate permutations. To see completeness, translate the image of zero
back to zero and compose with the inverse permutation of its \(p\) neighbors.
An automorphism fixing zero and these neighbors fixes each vertex \(v\),
since its weight \(h(v,0)\) and distances \(h(v,e_i)=h(v,0)+1-2v_i\)
determine its bits. The group has order \(2^p p!\). It preserves Hamming
distance and commutes with \(A_p\), since translations commute and coordinate
permutations fix the all-ones vector. If \(\rho=g\tau_zg^{-1}\) is a stored
representative, then \(A_p\rho=g(A_p\tau_z)g^{-1}\). Applying \(g^{-1}\)
to every vertex on every certified path preserves endpoints, arc incidence,
simplicity and length.

The generator enumerates permutations as disjoint nontrivial directed
cycles, with all other vertices fixed. Starting each cycle at its smallest
vertex removes cyclic rotations. At the smallest remaining vertex it either
fixes that vertex or selects its cycle, with a cost budget of eight. For a
partial cycle, the cost spent plus the Hamming distance back to its start is
a lower bound on the cost of any completion by the triangle inequality.
Each nontrivial cycle costs at least two. These facts justify the pruning.
Sorting the labeled population and removing whole orbits gives the
lexicographically least member of each orbit.

The audit reconstructs the population by a different rule. For \(g\in G_p\),
a permutation fixed by conjugation commutes with \(g\). Such a permutation
sends each vertex cycle of \(g\) to a distinct equal-length cycle of \(g\)
by a cyclic shift. Conversely, these assignments define every commuting
permutation, since the image of a cycle's first vertex determines all images
on that cycle. The audit chooses target cycles and shifts, charging their
exact displacement against the budget. It also prunes when the number of
already occupied target cycles in the unprocessed suffix exceeds the
remaining budget. Each such cycle forces its corresponding source cycle
to move to a different target cycle, costing at least one. The identity
calculation gives the entire labeled population. Partitioning this population
by conjugation gives the canonical keys and sizes checked against the file.
Burnside's lemma gives a second orbit count at each displacement \(k\):

\[
\#(\text{orbits at }k)=
\frac{\sum_{g\in G_p}|\{\rho\in\mathrm{Sym}(Q_p):
                \Delta(\rho)=k,\ g\rho=\rho g\}|}{2^p p!}.
\]

The columns list counts for \(k=0,2,4,6,8\) in that order. Coordinate balance
excludes odd displacement.

| Cube | Group order | Labeled permutations | Burnside fixed-point sums | Direct orbits | Total orbits |
|---|---:|---|---|---|---:|
| \(Q_1\) | 2 | 1, 1, 0, 0, 0 | 2, 2, 0, 0, 0 | 1, 1, 0, 0, 0 | 2 |
| \(Q_2\) | 8 | 1, 4, 14, 4, 1 | 8, 8, 32, 8, 8 | 1, 1, 4, 1, 1 | 8 |
| \(Q_3\) | 48 | 1, 12, 114, 876, 3855 | 48, 48, 288, 1296, 4800 | 1, 1, 6, 27, 100 | 135 |
| \(Q_4\) | 384 | 1, 32, 688, 12512, 201240 | 384, 384, 3072, 19200, 244608 | 1, 1, 8, 50, 637 | 697 |

The 637 displacement-eight \(Q_4\) orbits have 1, 2, 3, or 4 active
coordinates in 6, 106, 330, and 195 cases, respectively.

A shortest path flips the differing coordinates exactly once in some order.
The generator enumerates all such orders per commodity and searches for a
selection with disjoint directed arcs. The audit recomputes each
\(A_p\circ\rho\) and checks every path for correct endpoints, cube adjacency,
simplicity, fixed points, directed-arc disjointness and shortest length.
The existence argument uses the checked paths directly.

| Cube | Shortest witnesses | Shortest UNSAT | Shortest unknown | Ordinary fallback witnesses |
|---|---:|---:|---:|---:|
| \(Q_1\) | 2 | 0 | 0 | 0 |
| \(Q_2\) | 8 | 0 | 0 | 0 |
| \(Q_3\) | 135 | 0 | 0 | 0 |
| \(Q_4\) | 697 | 0 | 0 | 0 |
| **Total** | **842** | **0** | **0** | **0** |

This supplies every \(A_p\circ\tau_z\) witness needed above for \(1\le p\le4\).
The skew product proves the theorem in all dimensions. \(\square\)

## Proof checks and source status

The audit compares exact canonical keys as well as counts, so a duplicated
representative cannot mask an omitted orbit. Directed arcs are ordered pairs,
so using opposite directions of the same edge is permitted. The fixed-point
rule applies to \(\sigma\) and its local demands. A fixed point of \(\tau\)
contributes a full antipodal demand. The lifting tests include four separate
displacement-two fibers and a single displacement-eight fiber, with
noncanonical local permutations transported by conjugation.

Baudon, Fertin, and Havel (2001), Theorem 2, p. 48, corroborates ordinary
routing for every \(Q_4\) permutation. Their pp. 44–45 report Darmet's
\(Q_4\) obstruction as a partial bijection whose every completion fails
shortest routing. They also identify Lubiw's \(Q_5\) permutation obstruction
to shortest routing. Both concern the shortest-path strengthening of
Szymanski's conjecture. This proof uses the 842 certificates and requires no
external low-dimensional routing theorem. Its hypothesis is
\(\Delta(\tau)\le8\). No novelty claim is made.
[Baudon–Fertin–Havel (2001)](https://dept-info.labri.fr/~baudon/Articles/PermutationsHn-versionDAM.pdf)
and [Lubiw (1990)](https://doi.org/10.1016/0020-0190(90)90106-8).

Replay from the repository root with

~~~sh
PATH="/opt/homebrew/bin:$PATH" ./scripts/replay-handoffs.sh
~~~

The certificates, audit and checksums are listed in the [manifest](../results/2026-12-09-slack-eight/manifest.md).
