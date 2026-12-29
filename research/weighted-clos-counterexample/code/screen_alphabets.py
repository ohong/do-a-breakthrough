"""Exact local profile enumeration and alphabet screening."""

import argparse
import json
from collections import defaultdict
from fractions import Fraction
from itertools import combinations, combinations_with_replacement
from math import inf, lcm
from pathlib import Path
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
        check_deadline(deadline)
        return {(0,) * dimension: ()}
    result = {}
    for packing in combinations_with_replacement(bins, size):
        check_deadline(deadline)
        counts = tuple(map(sum, zip(*packing)))
        if counts not in result:
            result[counts] = packing
    check_deadline(deadline)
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


def expand_profile(profile, rates):
    profile = tuple(profile)
    rates = tuple(rates)
    if len(profile) != len(rates):
        raise ValueError("profile and rates must have the same length")
    return tuple(rate for rate, count in zip(rates, profile) for _ in range(count))


def three_bin_profiles(bins):
    bins = tuple(bins)
    pairs = {tuple(map(sum, zip(a, b))) for a, b in combinations_with_replacement(bins, 2)}
    return {tuple(map(sum, zip(pair, b))) for pair in pairs for b in bins}


def screen(weights):
    weights = normalize_alphabet(weights)
    rates, capacity = integer_rates(weights)
    bins = one_bin(rates, capacity)
    loads = {p: sum(expand_profile(p, rates)[::5]) for p in three_bin_profiles(bins)}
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


def grid_alphabets(limit, size):
    seen = set()
    for denominator in range(size, limit + 1):
        for numerators in combinations(range(denominator, 0, -1), size):
            weights = tuple(Fraction(n, denominator) for n in numerators)
            if weights not in seen and weights[-1] <= Fraction(1, 2) < weights[0]:
                seen.add(weights)
                yield weights


def scan(limit, size=3):
    if type(size) is not int or size < 2:
        raise ValueError("alphabet size must be an integer of at least two")
    groups = defaultdict(list)
    counts = defaultdict(int)
    for weights in grid_alphabets(limit, size):
        bins, report = screen(weights)
        counts[report["classification"]] += 1
        if report["classification"] == "SURVIVES":
            groups[bins].append(report["alphabet"])
    return dict(max_common_denominator=limit, alphabets=sum(counts.values()), counts=dict(counts),
                survivor_families=[dict(one_bin=bins, alphabets=groups[bins])
                                   for bins in sorted(groups)])


def certify_split_greedy(weights):
    """Bound blocked colours over every local state allowed by split-and-greedy."""
    rates, capacity = integer_rates(weights)
    profiles = three_bin_profiles(one_bin(rates, capacity))
    intact = {}
    for profile in sorted(profiles):
        edges = expand_profile(profile, rates)
        if sum(edges[::4]) > capacity:
            intact[profile] = edges

    bounds = {}
    for index, rejected in enumerate(rates):
        saturating = [
            edges for profile, edges in intact.items()
            if profile[index] and sum(profile[:index + 1]) >= 6
        ]
        if not saturating:
            continue
        threshold = capacity - rejected + 1
        saturated_bound = max(saturated_blocks(edges, rejected, capacity) for edges in saturating)
        opposite_bound = max(3, max((sum(edges) - rejected) // threshold for edges in intact.values()))
        bounds[str(rejected)] = {"saturated": saturated_bound, "opposite": opposite_bound}

    return dict(rates=rates, capacity=capacity,
                intact_profiles=[p for p, edges in intact.items() if len(edges) >= 6],
                possible_rejected_weights=[int(rate) for rate in bounds], bounds=bounds,
                certified=all(b["saturated"] + b["opposite"] <= 4 for b in bounds.values()))


def saturated_blocks(edges, rejected, capacity):
    remaining = list(edges)
    remaining.remove(rejected)
    eligible = tuple(rate for rate in remaining if rate >= rejected)
    states = set()
    for anchors in set(combinations(eligible, 5)):
        extras = remaining.copy()
        for rate in anchors:
            extras.remove(rate)
        loads = {tuple(sorted(anchors))}
        for rate in extras:
            # An extra edge may be pending. The colour loads determine all future moves.
            loads |= {
                tuple(sorted(load[:i] + (load[i] + rate,) + load[i + 1:]))
                for load in loads for i in range(5) if load[i] + rate <= capacity
            }
        states.update(loads)
    return max(sum(load + rejected > capacity for load in state) for state in states)


def divisible_family_index(limit, size):
    index = {}
    for weights in grid_alphabets(limit, size):
        light = [weight for weight in weights if 2 * weight <= 1]
        if all((a / b).denominator == 1 for a, b in zip(light, light[1:])):
            index.setdefault(one_bin(*integer_rates(weights)), list(map(str, weights)))
    return index


WAVE2_TARGETS = {
    "G2": "9/12,7/12,6/12,4/12",
    "F1": CONTROLS["F1"],
    "unit_42": "1,1/2,1/3",
    "unit_7": "1,4/11,3/11",
    "unit_4": "1,1/3,4/15",
    "unit_10": "1,5/12,1/4",
    "degree6_three": "11/15,5/15,4/15",
    "degree6_four": "11/15,8/15,5/15,4/15",
    "degree11_three": CONTROLS["F2"],
    "degree11_four": "13/16,9/16,7/16,3/16",
    "block5_four14": "10/14,7/14,5/14,3/14",
    "block5_four10": "7/10,5/10,4/10,3/10",
}


def wave2_controls():
    indices = {size: divisible_family_index(16, size) for size in (3, 4)}
    reports = {}
    for name, raw in WAVE2_TARGETS.items():
        weights = alphabet(raw)
        bins, report = screen(weights)
        reports[name] = dict(screen=report, split=certify_split_greedy(weights),
                             divisible_equivalent=indices[len(weights)].get(bins))
    split = {"G2", "F1", "unit_42", "unit_7", "unit_4", "unit_10"}
    block = {"block5_four14", "block5_four10"}
    degrees = {"degree6_three": 6, "degree6_four": 6,
               "degree11_three": 11, "degree11_four": 11}
    def eliminated(report):
        return (report["split"]["certified"] or report["divisible_equivalent"] is not None
                or report["screen"]["classification"] != "SURVIVES")

    passed = all(eliminated(reports[name]) for name in split)
    passed &= all(reports[name]["split"]["certified"] for name in ("G2", "F1", "unit_7"))
    passed &= all(Fraction(reports[name]["screen"]["max_s"]) <= 1 for name in block)
    passed &= all(not eliminated(reports[name]) and
                  reports[name]["screen"]["min_violation_degree"] == degree
                  for name, degree in degrees.items())
    return dict(passed=passed, targets=reports)


def rescreen_families(wave1):
    divisible = divisible_family_index(16, 3)
    families = []
    counts = defaultdict(lambda: {"families": 0, "alphabets": 0})
    for family in wave1["survivor_families"]:
        members = family["alphabets"]
        if not members:
            raise ValueError("a one-bin family must contain at least one alphabet")
        key = tuple(sorted(map(tuple, family["one_bin"])))
        for member in members:
            weights = tuple(map(Fraction, member))
            if weights != normalize_alphabet(weights) or one_bin(*integer_rates(weights)) != key:
                raise ValueError(f"alphabet {member} does not match the family's one-bin profiles")
        equivalent = divisible.get(key)
        if equivalent is not None:
            evidence = dict(method="divisible_light", representative=equivalent)
        else:
            evidence = dict(method="survives")
            for member in members:
                certificate = certify_split_greedy(map(Fraction, member))
                if certificate["certified"]:
                    evidence = dict(method="split_greedy", representative=member,
                                    certificate=certificate)
                    break
        counts[evidence["method"]]["families"] += 1
        counts[evidence["method"]]["alphabets"] += len(members)
        families.append(dict(family, **evidence))
    return dict(counts=dict(counts), families=families)


def catalog_json(value, depth=0):
    indent = "  " * depth
    if isinstance(value, dict) and value:
        items = (f"{json.dumps(key)}: {catalog_json(item, depth + 1)}"
                 for key, item in sorted(value.items()))
        return "{\n" + ",\n".join(indent + "  " + item for item in items) + "\n" + indent + "}"
    if isinstance(value, list) and value and isinstance(value[0], dict):
        items = (json.dumps(item, sort_keys=True) for item in value)
        return "[\n" + ",\n".join(indent + "  " + item for item in items) + "\n" + indent + "]"
    return json.dumps(value, sort_keys=True)


def write_wave2_catalog(directory):
    families = directory / "wave1-families-rescreen.json"
    targets = directory / "four-weight-targets.json"
    for path in (families, targets):
        if path.exists() or path.is_symlink():
            raise FileExistsError(f"catalog output already exists: {path}")
    wave1_path = (Path(__file__).resolve().parents[1] /
                  "results/2026-12-09-three-weight-cegar/alphabet-scan.json")
    wave1 = json.loads(wave1_path.read_text())
    reports = {
        families: rescreen_families(wave1),
        targets: dict(wave2_controls(), bounded_scan=scan(12, size=4)),
    }
    if not reports[targets]["passed"]:
        raise ValueError("Wave 2 named controls disagree with expected outcomes")
    directory.mkdir(parents=True, exist_ok=True)
    for path, report in reports.items():
        with path.open("x", encoding="utf-8") as file:
            file.write(catalog_json(report) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("controls", "scan", "wave2-controls", "wave2-catalog"), required=True)
    parser.add_argument("--max-denom", type=int, default=16)
    parser.add_argument("--size", type=int, choices=(3, 4), default=3)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    if args.max_denom < 1:
        parser.error("--max-denom must be positive")
    if args.mode == "wave2-catalog":
        if args.output_dir is None:
            parser.error("--mode wave2-catalog requires --output-dir")
        try:
            write_wave2_catalog(args.output_dir)
        except FileExistsError as error:
            parser.error(str(error))
        return 0
    if args.mode == "wave2-controls":
        result = wave2_controls()
    elif args.mode == "controls":
        result = controls()
    else:
        result = scan(args.max_denom, args.size)
    print(json.dumps(result, sort_keys=True))
    return 0 if result.get("passed", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
