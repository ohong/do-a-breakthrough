# QA run · December 29, 2026

**Fixed 36 verified issues.** The seventh independent pass found no further defects. Searches now protect existing evidence, replay catches incomplete handoffs, and the documented examples use fresh destinations. All 68 existing tests passed, including eight routing tests run separately. Replay checked all 22 checksum entries across five manifests.

Timed searches varied. Two local routing runs each solved 82 of 84 cases within the limit, compared with 83 in the archive. Both timed-out inputs have independently verified saved witnesses. All 195 research JSON files are unchanged.

This repository ships an agent skill, examples and command-line studies. It has no runnable UI. We followed the first-time reader and agent workflows, using terminal output, file comparisons and checksums in place of screenshots. Separate testers, fixers and reviewers used disposable data. No new test suites were added.

| Round | Found | Verified | Major | Minor | Cosmetic | Fixed | Rejected by review | Remaining |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| 1 | 14 | 14 | 6 | 8 | 0 | 14 | 1 returned, corrected | 0 |
| 2 | 7 | 7 | 3 | 4 | 0 | 7 | 2 returned, corrected | 0 |
| 3 | 5 | 5 | 1 | 4 | 0 | 5 | 0 | 0 |
| 4 | 4 | 4 | 0 | 4 | 0 | 4 | 0 | 0 |
| 5 | 5 | 5 | 1 | 3 | 1 | 5 | 0 | 0 |
| 6 | 1 | 1 | 0 | 1 | 0 | 1 | 0 | 0 |
| 7 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **Total** | **36** | **36** | **11** | **24** | **1** | **36** | **3 returned, corrected** | **0** |

The review column counts first revisions sent back for correction. There were no blockers. All times are local to Vancouver.

## Round 1 · Following the instructions

- 10:53–10:54 — Confirmed the dedicated worktree and `codex/qa-swarm-20261229` branch at `5bbeddf`, equal to remote main. Read the README and contribution guidance. Saved the supplied QA skill under the ignored `.agents/` directory. The original replay passed 7 Node and 53 Python tests. The separate routing suite passed 8/8.
- 10:56 — Ran the README’s interactive `npx skills add` command from a disposable project and home with telemetry disabled. Found exactly one skill. All three installed files matched the checkout byte for byte. Walked through the playbook without sending a research request to a model.
- 10:57–11:01 — The first tester reported 11 issues. Cross-checks added three more. Of 43 external URLs, two Buffalo PDFs returned 404 and a Weizmann connection reset. The first local scan resolved 33 links and caught a Python excerpt labeled as shell.
- 11:02 — Kept `a78eca8`. A duplicate Q5 case and an altered orbit size each passed the old slack-six audit. Both now fail. Reordered valid input still reproduces the report of 961 certificates and 22,594 directed-arc occurrences.
- 11:04 — Kept `349ed60`. A terminated flooding trace, same-round repeats and a delay of `1e20` no longer pass as cycles. Punctuation in vertex names no longer merges distinct states. Both shipped witnesses and the calibration retained identical output. The alternate witness still passes with only messages in flight at the repeat.
- 11:05 — Repeated the 84-case routing experiment with a 20-second limit per case. All inputs and the 2,000-sample metric report matched the archive. Z3 5.4.1 returned 82 SAT and two timeouts, versus 83 SAT and one timeout saved under 4.15.4. The 82 new certificates passed verification. The two timed-out inputs matched verified saved witnesses using 136 and 154 arcs. A separate path search found the 136-arc witness again.
- 11:07–11:09 — Kept `532ed6d` and `df0256a`. All three guided Clos examples previously targeted occupied paths. All completed in a fresh directory. Four CLIs each rejected eight invalid solver limits. Replaced the unavailable links with the verified DOI and an accessible research copy. All 14 weighted checksums passed after updating the two edited manifest digests.
- 11:09 — Kept `a06222d` and `08e69e2`. Empty or duplicated batches and a missing or damaged Q5 witness now fail. Review caught an initial rejection of legitimate extra attempts. The revision accepts those attempts while requiring the named witness. Identity routing returns zero-arc paths and invalid inputs fail separately from solver timeouts. Ten archive-directed output arguments across five documents now use fresh paths.
- 11:10 — Replay at `08e69e2` passed all 60 existing tests, both routing report comparisons, the 842 slack-eight certificates and every manifest check. Replay reads committed `HEAD`, so working changes were also checked directly.

## Round 2 · Reusing outputs and interrupting searches

- 11:11–11:14 — A fresh tester found seven more issues on `08e69e2`. The retired pilot completed all 486 topologies. The structural example verified 869 low-slack route families.
- 11:18 — Kept `5aeecc6`. A literal export passed 9/9 checksums while omitting `sources.md`. The corrected export passed 10/10 and matched all 11 entries in the informed packet. A manually prepared blind packet excluded tagged prior results.
- 11:18 — Kept `2e3c5a4`. A second identity in place of the Q1 swap previously passed the audit and the saved comparison. It now fails. Strict replay checks the exact 52 Q1 and Q2 cases and the distinct input counts and modes of the other 32. The valid report remained byte-identical after reversing the summary. A fresh 84-case batch matched the earlier local run.
- 11:19–11:20 — Kept `158ffcb`. One command could overwrite its own input or silently replace requested JSON with SMT-LIB. Review caught a partial write through case aliases on macOS. All 13 path-conflict probes now fail cleanly. Valid paired outputs and status 2 for genuine timeouts still work. The handoff, eight routing tests and slack-six regeneration passed.
- 11:21–11:23 — Kept `16e9f5a` and `5a4f423`. Five weighted search commands preserved existing outputs. Both catalog files matched the originals. A one-microsecond marked run reported 0 labels scanned, down from 234,256. A complete run still scanned 234,256, retained 3,512 and matched the saved digest.
- 11:24 — Kept `b7c4cf3`. Two simple-graph surveys now skip 3 and 13 impossible buckets respectively instead of crashing. Ordinary seeded selections stayed identical. On 10 ms and 1 ms budgets, fixed runs that took about 204 ms and 50 ms stopped at 10.0 ms and 1.4 ms. Review returned the first fix because a colour check could start with a stale allowance. The recheck confirmed calls use the remaining budget. All 60 replay tests passed. All 56 local links, including 10 heading targets, resolved and all 21 shell examples passed syntax checks.

## Round 3 · Fresh first-time pass

- 11:25 — Started a fresh review at `b7c4cf3`. Discarded an earlier timing comparison because two imported files changed during it. Ran the examples sequentially from a fixed Git archive with temporary output directed into the worktree.
- 11:26 — Three-weight screening matched the saved file byte for byte. Five runs matched the stored seeds, selected topologies and bucket data. All 90 cases in the two expanded runs finished locally, compared with 14 historical timeouts. All 15 exhaustive cases matched by topology and status.
- 11:27–11:28 — Installed the archive into a project with spaces in its path. Exactly one skill was found and all three files matched. The 30-case N3 survey had 27 exhausted topologies and three timeouts, versus 26 and four originally. All four longer reruns from the notes matched their original outcomes.
- 11:29–11:31 — A fresh tester identified five issues, including contradictory JSON keys and a substituted Q3 example. The N2 pilot matched the previous run’s 486 topology IDs and statuses. The three guided runs preserved the recorded seeds, parameters and topology selections across 8, 18 and 64 result rows.
- 11:33 — Kept `0a5b7b6` and `f3af72c`. The study’s three-source witness previously failed the two-source check. The verifier now accepts its period-five repeat at rounds 4 and 9. Default CLI output was byte-identical. Ragged matrices and invalid rates now exit 2 with a flag-specific usage error. Twelve malformed examples left no output.
- 11:34 — Kept `f57dd77`. After changing the saved screening flag and removing its checksum inside a disposable archive, the old full replay passed. The revised replay exited 1 and named the missing file. Review rejected all 22 single omissions and all 22 duplicate entries across five manifests. Reordered complete manifests passed.
- 11:35 — Kept `52accb7` and `3651fdb`. Conflicting JSON fields and valid substitutions for the named Q3–Q5 inputs had passed the saved byte comparison. Both now fail. Strict replay checks all 84 names, dimensions, permutations and modes. Generic audits still accept smaller batches. The three standalone audits accepted the original evidence in isolation and rejected nested duplicates.
- 11:36 — At `3651fdb`, all 60 replay tests, 22 checksums and eight separate routing tests passed. Both fresh routing runs passed strict calibration despite having different timeouts from the saved study.

## Round 4 · Fresh first-time pass

- 11:36 — A fresh tester started at `3651fdb` with no prior reports.
- 11:38 — All 28 Python files passed a Python 3.10 syntax parse. All five JavaScript files passed `node --check`. The two JSON examples and the Python excerpt parsed successfully. The optional `uv` setup created a clean Python 3.12 environment and resolved `z3-solver` in dry-run mode.
- 11:40 — Reproduced four minor issues from the fresh pass on a clean archive of `3651fdb`. The flooding CLI printed success after ignoring a file argument. A weighted search completed and lost its output when a parent directory was absent. Two routing audits printed tracebacks for `{}`. The retired N2 verifier failed to return a JSON verdict for a list-valued schema.
- 11:42 — Kept `94d301d`. Flooding help now describes the bundled examples. Nine unsupported argument combinations exited 2 with no success output. Normal output remained byte-identical.
- 11:44 — Kept `2bc03d3` and `2c0e402`. Of 32 malformed routing inputs, 18 originally produced tracebacks. All 32 now fail cleanly. Three standalone audits retained identical valid output. The N2 verifier returned a JSON error for an unsupported schema and preserved existing valid and inconclusive outcomes.
- 11:46 — Kept `b337162`. Five searches now save results under missing parent directories. Six commands rejected existing files, symlinks and unusable parents. A discrete search can create its requested directory even when it finds no witness. In that case it still leaves no witness file.
- 11:46 — A clean Git archive contained both shared output helpers and passed the four original reproductions. The 60 replay tests, eight routing tests and all 22 checksum entries passed on the committed branch.

## Round 5 · Fresh first-time pass

- 11:46–11:47 — A fresh tester started from `b337162` without earlier reports. All 23 Python CLI help screens and Node help worked from the archive. All 29 current Python files parsed for Python 3.10.
- 11:49 — Repeated the three guided examples on the archived branch after revising the writer. All 90 result rows matched the saved input selections. The marked run again matched its saved digest. Rebuilding the single-cycle evidence revealed a discrepancy in the generated description. A separate routing probe exposed a late output failure when a regular file was used as a parent directory.
- 11:51 — Kept `55fe774`. Optimized Python stripped 26 assertions yet still printed successful verification. The structural audit now refuses optimized execution. It also rejects limits outside 1–4 before printing any results. All four supported limits preserved the original output.
- 11:51 — Kept `998bd8d`. The generated note now describes 160 per-path counts covering 8,764 flow checks. All seven files match the archive byte for byte. Passing an existing destination now yields a usage error instead of a traceback.
- 11:54 — Kept `ddf5b4a`. The metric scan refused a file used as a parent directory before starting. A read-only batch directory previously let case 1 start and now fails before any case. New nested outputs and directory symlinks remained usable.
- 11:54 — The full replay, eight separate routing tests and all 22 checksum entries passed. An isolated install from the committed archive found one skill. Its three files matched the source and its informed handoff listed all 11 required entries.

## Round 6 · Fresh first-time pass

- 11:55 — A new tester began at `ddf5b4a` without previous reports.
- 11:57 — Confirmed a timeout overrun in the separate shortest-path search. With a 1 ms limit the documented Q5 example reported SAT after 31.3 ms. A Q6 antipodal example took 685 ms with a 50 ms limit. The search excluded candidate generation from its timer and only checked the limit between trials.
- 12:00 — Kept `1b19de8`. The same examples returned `inconclusive` at 1.07 ms and 50.09 ms. The normal Q5 run reproduced all 32 saved paths and 136 arcs. Across nine paired runs its median time went from 31.2 to 31.6 ms. All 128 smaller seeded comparisons preserved their outcomes and witnesses. Independent review also interrupted a sparse Q7 example during setup and candidate selection.
- 12:00 — Replayed the committed archive. The 60 tests and all 22 checksum entries passed. The separate handoff rerun passed eight routing tests and reproduced both saved reports byte for byte.

## Round 7 · Fresh first-time pass

- 12:00 — A new tester began at `1b19de8` without previous reports.
- 12:01 — An isolated install from this commit again found one skill. All three files matched, and the 11 informed handoff entries were present in the instructions. All 56 local links, including 10 heading targets, resolved. All 21 shell examples passed syntax checks, as did 29 Python files and five JavaScript files. Compared the branch with `5bbeddf` and confirmed all 195 research JSON files, the SMT-LIB formula, tests, typeset source and PDF were unchanged.
- 12:03 — The fresh tester found no defects. Both flooding witnesses repeated after five rounds and the calibration after eight. All five Clos control commands passed. The routing handoff matched both saved reports. Removing the required witness, changing an endpoint or damaging a slack-six path in disposable copies caused each audit to exit 1. The clean pass met the stopping condition.

## Limits

The runs used the installed Node.js 26.15.0, Python 3.15.2 and Z3 5.4.1. The optional setup stopped before downloading a second solver to keep disk use low. Deadlines are cooperative, so in-progress solver calls can finish slightly late. Some publishers restricted automated access. HTTP responses alone do not verify the underlying papers or social posts. These checks cover the tooling and saved evidence. **Not expert reviewed.**

## Open questions

None.

## Proposals needing approval

None.
