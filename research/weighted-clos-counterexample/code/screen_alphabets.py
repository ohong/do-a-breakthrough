"""Exact local profile enumeration and alphabet screening."""

import argparse
import json
from collections import defaultdict
from fractions import Fraction
from itertools import combinations, combinations_with_replacement
from math import inf, lcm
import time


def normalize_alphabet(weights, *, deadline=inf):
    check_deadline(deadline)
    unique = set()
    for index, weight in enumerate(weights):
        if index % 256 == 0:
            check_deadline(deadline)
        if type(weight) not in (int, Fraction) or not 0 < weight <= 1:
            raise ValueError("alphabet weights must be exact integers or Fractions in (0, 1]")
        unique.add(Fraction(weight))
    if not unique:
        raise ValueError("alphabet weights must be exact integers or Fractions in (0, 1]")
    check_deadline(deadline)
    result = tuple(sorted(unique, reverse=True))
    check_deadline(deadline)
    return result


def alphabet(text, *, deadline=inf):
    check_deadline(deadline)
    parsed = []
    for index, part in enumerate(text.split(",")):
        if index % 256 == 0:
            check_deadline(deadline)
        parsed.append(Fraction(part))
    return normalize_alphabet(parsed, deadline=deadline)


def integer_rates(weights, *, deadline=inf):
    """Return descending distinct integer rates and their common capacity."""
    weights = normalize_alphabet(weights, deadline=deadline)
    capacity = 1
    for index, weight in enumerate(weights):
        if index % 256 == 0:
            check_deadline(deadline)
        capacity = lcm(capacity, weight.denominator)
    rates = []
    for index, weight in enumerate(weights):
        if index % 256 == 0:
            check_deadline(deadline)
        rates.append(int(weight * capacity))
    check_deadline(deadline)
    return tuple(rates), capacity


def check_deadline(deadline):
    if time.monotonic() >= deadline:
        raise TimeoutError("total/topology time limit during profile/master construction")


def one_bin(rates, capacity, *, deadline=inf):
    """Enumerate legal count vectors in the supplied integer-rate order."""
    check_deadline(deadline)
    rates = tuple(rates)
    if not rates or type(capacity) is not int or capacity <= 0 or not all(
            type(rate) is int and 0 < rate <= capacity for rate in rates):
        raise ValueError("bin rates and capacity must be positive integers with rates at most capacity")

    profiles = []
    counts = [0] * len(rates)
    stack = [(capacity, 0)]
    while stack:
        check_deadline(deadline)
        index = len(stack) - 1
        remaining, count = stack[-1]
        cost = count * rates[index]
        if cost > remaining:
            stack.pop()
            continue
        counts[index] = count
        stack[-1] = (remaining, count + 1)
        if index + 1 == len(rates):
            profiles.append(tuple(counts))
        else:
            stack.append((remaining - cost, 0))
    return tuple(profiles)


def packings(bins, size, *, deadline=inf):
    """Map each feasible profile to one exact packing into size bins."""
    check_deadline(deadline)
    if type(size) is not int or size < 0:
        raise ValueError("bin count must be a nonnegative integer")
    if size == 0:
        dimension = len(next(iter(bins), ()))
        return {(0,) * dimension: ()}
    result = {}
    for packing in combinations_with_replacement(bins, size):
        check_deadline(deadline)
        counts = tuple(map(sum, zip(*packing)))
        if counts not in result:
            result[counts] = packing
    return result


def block_load(counts, rates):
    """Compute the block sum with counts aligned to the supplied rates."""
    counts = tuple(counts)
    rates = tuple(rates)
    if len(counts) != len(rates):
        raise ValueError("profile and rates must have the same length")
    if not all(type(count) is int and count >= 0 for count in counts):
        raise ValueError("profile counts must be nonnegative integers")
    if not all(type(rate) is int and rate > 0 for rate in rates):
        raise ValueError("block rates must be positive integers")
    degree = 0
    load = 0
    for rate, count in sorted(zip(rates, counts), reverse=True):
        start = (degree + 4) // 5
        degree += count
        load += ((degree + 4) // 5 - start) * rate
    return load


def screen(weights):
    weights = normalize_alphabet(weights)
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
