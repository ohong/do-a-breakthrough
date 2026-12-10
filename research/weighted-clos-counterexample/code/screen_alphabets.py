"""Exact local profile enumeration and alphabet screening."""

import argparse
import json
from collections import defaultdict
from fractions import Fraction
from itertools import combinations, combinations_with_replacement
from math import lcm


def alphabet(text):
    weights = tuple(sorted({Fraction(part) for part in text.split(",")}, reverse=True))
    if not weights or not all(0 < weight <= 1 for weight in weights):
        raise ValueError("alphabet weights must be in (0, 1]")
    return weights


def integer_rates(weights):
    capacity = lcm(*(weight.denominator for weight in weights))
    return tuple(int(weight * capacity) for weight in weights), capacity


def one_bin(rates, capacity):
    def visit(index, remaining, prefix):
        if index == len(rates):
            yield prefix
            return
        rate = rates[index]
        for count in range(remaining // rate + 1):
            yield from visit(index + 1, remaining - count * rate, (*prefix, count))

    return tuple(visit(0, capacity, ()))


def packings(bins, size):
    """Map each feasible profile to one exact packing into size bins."""
    result = {}
    for packing in combinations_with_replacement(bins, size):
        counts = tuple(map(sum, zip(*packing)))
        if counts not in result:
            result[counts] = packing
    return result


def block_load(counts, rates):
    degree = 0
    load = 0
    for count, rate in zip(counts, rates):
        start = (degree + 4) // 5
        degree += count
        load += ((degree + 4) // 5 - start) * rate
    return load


def screen(weights):
    rates, capacity = integer_rates(weights)
    bins = one_bin(rates, capacity)
    loads = {p: block_load(p, rates) for p in packings(bins, 3)}
    maximum = max(loads.values())
    minimum_degree = min((sum(p) for p, s in loads.items() if s > capacity), default=None)
    light = [weight for weight in weights if weight <= Fraction(1, 2)]
    divisible = all((a / b).denominator == 1 for a, b in zip(light, light[1:]))
    block = maximum <= capacity
    classification = {
        (True, True): "ELIMINATED_BOTH",
        (True, False): "ELIMINATED_BLOCK5",
        (False, True): "ELIMINATED_DIVISIBLE_LIGHT",
        (False, False): "SURVIVES",
    }[block, divisible]
    return bins, dict(
        alphabet=list(map(str, weights)), profiles=len(loads),
        max_s=str(Fraction(maximum, capacity)), min_violation_degree=minimum_degree,
        max_profiles=sorted(p for p, s in loads.items() if s == maximum),
        min_violation_profiles=sorted(p for p, s in loads.items()
                                      if s > capacity and sum(p) == minimum_degree),
        divisible_light=divisible, classification=classification,
    )


CONTROLS = {
    "A1": "2/3,2/5,1/3", "A2": "7/12,5/12,1/3", "A3": "4/7,3/7,2/7",
    "A4": "5/8,3/8,1/4", "A5": "7/10,2/5,3/10", "B1": "9/12,7/12,4/12",
    "B2": "4/5,3/5,1/5", "B3": "15/20,12/20,8/20",
    "F1": "9/12,6/12,4/12", "F2": "13/16,7/16,3/16",
}


def controls():
    reports = {name: screen(alphabet(raw))[1] for name, raw in CONTROLS.items()}
    expected = {
        **{f"A{i}": "ELIMINATED_BLOCK5" for i in range(1, 6)},
        "B1": "ELIMINATED_DIVISIBLE_LIGHT", "B2": "ELIMINATED_DIVISIBLE_LIGHT",
        "B3": "ELIMINATED_BOTH", "F1": "SURVIVES", "F2": "SURVIVES",
    }
    passed = all(reports[name]["classification"] == status for name, status in expected.items())
    passed &= all((reports[name]["max_s"], reports[name]["min_violation_degree"]) == values
                  for name, values in {"F1": ("13/12", 6), "F2": ("19/16", 11),
                                        "B3": ("1", None)}.items())
    return dict(passed=passed, controls=reports)


def scan(limit):
    seen = set()
    groups = defaultdict(list)
    counts = defaultdict(int)
    for denominator in range(3, limit + 1):
        for numerators in combinations(range(denominator, 0, -1), 3):
            weights = tuple(Fraction(n, denominator) for n in numerators)
            if weights in seen or not weights[-1] <= Fraction(1, 2) < weights[0]:
                continue
            seen.add(weights)
            bins, report = screen(weights)
            counts[report["classification"]] += 1
            if report["classification"] == "SURVIVES":
                groups[bins].append(report["alphabet"])
    return dict(max_common_denominator=limit, alphabets=len(seen), counts=dict(counts),
                survivor_families=[dict(one_bin=bins, alphabets=groups[bins])
                                   for bins in sorted(groups)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("controls", "scan"), required=True)
    parser.add_argument("--max-denom", type=int, default=16)
    args = parser.parse_args()
    if args.max_denom < 1:
        parser.error("--max-denom must be positive")
    result = controls() if args.mode == "controls" else scan(args.max_denom)
    print(json.dumps(result, sort_keys=True))
    return 0 if result.get("passed", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
