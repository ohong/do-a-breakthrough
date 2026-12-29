# Wave 2 screening catalog

The archived Wave 1 scan supplies 88 surviving three-rate families with
258 alphabets. Wave 2 certifies four families with 63 alphabets. The
catalog retains the ordered one-bin vectors and all members of each family.

| Method | Families | Alphabets |
|---|---:|---:|
| Split and greedy | 3 | 53 |
| Equivalent divisible-light representative | 1 | 10 |
| Survive | 84 | 195 |

The named controls include G2, F1, four unit-rate family representatives,
and the six candidates in the ranking. The bounded four-rate scan covers
mixed alphabets with common denominator at most 12. It uses block-of-five
and light divisibility. The named targets also use split and greedy and
divisible-light family transfer through denominator 16.

| Four-rate bounded scan | Alphabets |
|---|---:|
| Both original screens | 142 |
| Block of five only | 122 |
| Divisible light only | 554 |
| Survive across 217 families | 378 |
| Total | 1,196 |

For each split certificate, rates are integer numerators in descending
order and capacity is their common denominator. The certificate lists
intact profiles of degree at least six, possible rejected rates, and
the blocked-colour bounds by rate. The independent checker derives the
full profiles and bounds from scratch.

Run these commands from `research/weighted-clos-counterexample`.

```sh
out=$(mktemp -d "${TMPDIR:-/tmp}/clos.XXXXXX")
echo "$out"
python3 code/screen_alphabets.py --mode wave2-catalog --output-dir "$out"
cmp "$out/four-weight-targets.json" results/2026-12-09-wave2-screening/four-weight-targets.json
cmp "$out/wave1-families-rescreen.json" results/2026-12-09-wave2-screening/wave1-families-rescreen.json
python3 code/test_screen_alphabets_wave2.py
(cd results/2026-12-09-wave2-screening && shasum -a 256 -c manifest.sha256)
```

The two JSON files regenerate deterministically. The tests replay
named and transferred certificates, compare the bounded scan, and
compare the default three-weight scan with the preserved Wave 1 fixture.
The catalog records screen outcomes and contains no topology search.
