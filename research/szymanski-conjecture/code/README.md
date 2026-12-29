# Exact routing checker

This checker uses Z3 to decide whether a permutation in the bidirected
hypercube admits directed-arc-disjoint routes.

## Setup

Run the examples from the root of a Git clone. Use Python 3.10 or later
with the `z3-solver` package. If you need a temporary environment, set one
up with `uv` and keep using the same shell.

```sh
env_dir=$(mktemp -d "${TMPDIR:-/tmp}/routing.XXXXXX") &&
  uv venv --python python3 "$env_dir/venv" &&
  . "$env_dir/venv/bin/activate" &&
  uv pip install z3-solver
```

## Check one instance

Vertices are JSON integers `0..2^d-1`. Bit `i` is coordinate `i`. The
[saved Q3 example](../results/2026-07-23-exact-routing/q3-antipodal.instance.json)
maps each vertex to its opposite.

```json
{"dimension": 3, "permutation": [7, 6, 5, 4, 3, 2, 1, 0]}
```

Run an unrestricted check. It prints JSON with `"status": "sat"` and one path
for each of the eight sources.

```sh
(
  cd research/szymanski-conjecture/code &&
  python3 -B check.py ../results/2026-07-23-exact-routing/q3-antipodal.instance.json \
    --timeout-seconds 20
)
```

Add `--shortest-only` only for the calibration variant. Use `--output` to save
the JSON and `--smt2` to save the formula. Give each file a separate, unused
path. The solvers and audits refuse to overwrite existing files. For `check.py`,
exit status 0 means Z3 returned `sat` or `unsat`. Read the JSON to tell which.
Exit status 1 indicates an error and 2 means Z3 returned `unknown`.

## Repeat the experiments

To check the saved certificates, use the [re-entry commands](../handoff.md#re-entry-commands).
To run the solver again, give each batch a new or empty directory. The batch
allows 20 seconds per instance.

```sh
(
  set -e
  cd research/szymanski-conjecture/code
  work=$(mktemp -d "${TMPDIR:-/tmp}/routing.XXXXXX")
  echo "$work"
  python3 -B -m unittest -v test_routing.py
  python3 -B run_experiments.py --output-dir "$work" --timeout-seconds 20
  python3 -B metric_search.py --dimension 5 --samples 2000 --seed 1989 \
    --output "$work/metric-search.json"
)
```

Compare `status_counts` in the new `summary.json` with the
[original batch](../results/2026-07-23-exact-routing/summary.json)
(`83 sat`, `0 unsat`, `1 unknown`). Timings, paths and timeouts can vary.
The [original metric search](../results/2026-07-23-exact-routing/metric-search.json)
reported `strict_certificate_found: false` and a best gap of zero.

`routing.py` explains the binary-flow equivalence and independently validates
every extracted witness. If an unrestricted UNSAT result appears,
`run_experiments.py` saves the SMT-LIB formula and exits with status 3.
Such a result still needs a genuinely independent encoding to check it.
