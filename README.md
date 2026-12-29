# Do a Breakthrough

![Do a Breakthrough skill illustration](assets/do-a-breakthrough.png)

On July 22, 2026, [Dmitry Rybin](https://x.com/DmitryRybin1) posted a blunt
[update on X](https://x.com/DmitryRybin1/status/2079904005652893709):
“Dinitz-Garg-Goemans conjecture is false. This graph theory problem was open for
~30 years.”

The counterexample came out of a chat with GPT-5.6 Pro. Rybin had started by
asking it to “do a breakthrough” and find a structured counterexample. When the
model stalled, he kept pushing for a complete, unconditional result.

He pointed a strong model at a specific open problem, gave it time, and refused
to call partial progress a solution. We may be underusing the models we already
pay for.

`do-a-breakthrough` turns that method into a reusable agent skill. It helps
anyone choose a worthwhile, tractable open problem, define the exact solution
contract, calibrate known cases, pursue proof or counterexample routes, quarantine
unaudited claims, and return either an independently checked result or an honest
blocked handoff.

You do not need a mathematical background. Name a problem or an area that
interests you and let ChatGPT, Claude, or your coding agent work through the
research loop. Spend the usage you were going to waste on a shot at something
unsolved.

## Install

You’ll need Node.js 22.20.0 or later and `npx`. Run the interactive installer
from your project directory and choose your agent. By default, the skill
installs in that project.

```sh
npx skills add https://github.com/ohong/do-a-breakthrough
```

## Use

In Codex, open that project and name the skill in your request.

```text
Use $do-a-breakthrough to try to solve [a specific problem], find an unsolved problem in [number theory or another niche], or choose one for me.
```

In a plain chat, share the [skill instructions](skills/do-a-breakthrough/SKILL.md)
and [research playbook](skills/do-a-breakthrough/references/research-playbook.md)
with the model. See [examples of AI-assisted discovery](examples.md).

AI can produce convincing but false mathematics or mistake an old result for a
new one. Get an independent expert to check any claimed proof before you publish
or announce it.

## Replay the saved studies

From the root of a Git clone, run the checks for
[amnesiac flooding](research/amnesiac-flooding-counterexample/README.md),
[weighted Clos](research/weighted-clos-counterexample/README.md) and
[Szymanski’s Conjecture](research/szymanski-conjecture/README.md). You’ll need
Bash, Git, `tar`, `cmp`, `shasum`, Node.js and
[Python 3.10+ with `z3-solver`](research/szymanski-conjecture/code/README.md#setup).

```sh
bash scripts/replay-handoffs.sh
```

The script checks a temporary copy of the research saved in `HEAD`. It skips
uncommitted edits and exits with a nonzero status if a check fails.

---

Method inspired by [Shouqiao Wang](https://x.com/Qiaoqiao2001/status/2080003441821163958)
and [Dmitry Rybin](https://x.com/DmitryRybin1/status/2079904005652893709).

[Contribute](CONTRIBUTING.md) · [MIT License](LICENSE)
