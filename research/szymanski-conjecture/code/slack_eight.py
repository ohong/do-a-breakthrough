"""Generate routing certificates for all near-antipodal orbits at slack <= 8."""

from __future__ import annotations

import argparse
from collections import Counter
from itertools import permutations
import json

from evidence import fresh_output, write_new
from slack_six import conjugate, cube_automorphisms, near_antipodal, total_displacement


BUDGET = 8


def population(dimension):
    """Enumerate disjoint directed cycles by their smallest vertices."""
    order = 1 << dimension

    def rooted_cycles(start, path, spent):
        tail = path[-1]
        if len(path) > 1:
            yield path, spent + (tail ^ start).bit_count()
        for vertex in range(start + 1, order):
            step = (tail ^ vertex).bit_count()
            home = (vertex ^ start).bit_count()
            if vertex not in path and spent + step + home <= BUDGET:
                yield from rooted_cycles(start, (*path, vertex), spent + step)

    cycles = [list(rooted_cycles(start, (start,), 0)) for start in range(order)]
    tau = list(range(order))

    def extend(start, available, remaining):
        if not available or remaining < 2:
            yield tuple(tau)
            return
        while start not in available:
            start += 1
        available = available - {start}
        yield from extend(start + 1, available, remaining)
        for cycle, cost in cycles[start]:
            rest = cycle[1:]
            if cost <= remaining and available.issuperset(rest):
                for source, target in zip(cycle, (*rest, start)):
                    tau[source] = target
                yield from extend(start + 1, available.difference(rest), remaining - cost)
                for source in cycle:
                    tau[source] = source

    yield from extend(0, set(range(order)), BUDGET)


def orbit_representatives(dimension):
    automorphisms = tuple(cube_automorphisms(dimension))
    remaining = set(population(dimension))
    for tau in sorted(remaining):
        if tau in remaining:
            orbit = {conjugate(tau, transform) for transform in automorphisms}
            if not orbit <= remaining:
                raise ValueError("cycle enumeration is not closed under conjugation")
            remaining.difference_update(orbit)
            yield tau, len(orbit)


def shortest_paths(dimension, sigma):
    """Pack complete shortest-path options using exact backtracking."""
    options = []
    for source, target in enumerate(sigma):
        flips = [bit for bit in range(dimension) if (source ^ target) & (1 << bit)]
        candidates = []
        for sequence in permutations(flips):
            path = [source]
            mask = 0
            for bit in sequence:
                mask |= 1 << (path[-1] * dimension + bit)
                path.append(path[-1] ^ (1 << bit))
            candidates.append((mask, path))
        options.append(candidates)

    routing = [None] * len(sigma)

    def pack(pending, used):
        if not pending:
            return True
        best_source = None
        best_options = None
        for source in pending:
            viable = [(mask, path) for mask, path in options[source] if not mask & used]
            if not viable:
                return False
            if best_options is None or len(viable) < len(best_options):
                best_source, best_options = source, viable
        rest = tuple(source for source in pending if source != best_source)
        for mask, path in best_options:
            routing[best_source] = path
            if pack(rest, used | mask):
                return True
        return False

    if pack(tuple(range(len(sigma))), 0):
        return routing
    return None


def generate():
    records = []
    for dimension in range(1, 5):
        for tau, size in orbit_representatives(dimension):
            sigma = near_antipodal(tau, dimension)
            paths = shortest_paths(dimension, sigma)
            shortest_status = "sat"
            shortest_only = paths is not None
            detail = None
            if paths is None:
                from routing import solve_routing

                shortest_status = "unsat"
                detail = "Exhausted all arc-disjoint assignments of coordinate-order paths."
                result = solve_routing(dimension, sigma, timeout_ms=60_000)
                if result.status != "sat":
                    raise RuntimeError(
                        f"Q{dimension} tau={tau}: unrestricted {result.status}: "
                        f"{result.reason_unknown}"
                    )
                paths = [list(result.paths[source]) for source in range(len(tau))]
            records.append({
                "dimension": dimension,
                "displacement": total_displacement(tau),
                "orbit_size": size,
                "tau": tau,
                "sigma": sigma,
                "shortest_status": shortest_status,
                "shortest_detail": detail,
                "shortest_only": shortest_only,
                "paths": paths,
            })
    return {"orbits": records, "summary": summarize(records)}


def summarize(records):
    summary = []
    for dimension in range(1, 5):
        local = [record for record in records if record["dimension"] == dimension]
        labeled = Counter()
        for record in local:
            labeled[record["displacement"]] += record["orbit_size"]
        summary.append({
            "dimension": dimension,
            "labeled_by_displacement": dict(sorted(labeled.items())),
            "orbits_by_displacement": dict(sorted(Counter(
                record["displacement"] for record in local
            ).items())),
            "shortest_status": dict(sorted(Counter(
                record["shortest_status"] for record in local
            ).items())),
        })
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=fresh_output, required=True)
    args = parser.parse_args()
    payload = generate()
    lines = [json.dumps(record, sort_keys=True, separators=(",", ":"))
             for record in payload["orbits"]]
    summary = json.dumps(payload["summary"], indent=2, sort_keys=True)
    write_new(
        args.output,
        '{"orbits":[\n' + ',\n'.join(lines) + '\n],"summary":' + summary + '}\n',
    )
    print(summary)


if __name__ == "__main__":
    main()
