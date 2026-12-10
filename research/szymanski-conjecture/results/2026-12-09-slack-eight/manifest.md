# Slack-eight routing certificates

| File | Contents |
|---|---|
| orbits-and-certificates.json | Canonical \(\tau\), composed demand \(\sigma\), orbit size, displacement, shortest-search outcome, and path vertices in source order. |
| independent-audit.json | Independent population and orbit counts, Burnside sums, shortest outcomes, and validated arc totals. |
| manifest.sha256 | SHA-256 digests of both JSON files and this manifest. |

The archive contains 842 shortest-routing witnesses across \(Q_1\) through
\(Q_4\). The independent audit checked 41,464 directed-arc occurrences.
The ordinary fallback and unknown counts are both zero.

Run the repository replay script to regenerate and compare the certificate
bytes, verify the digests, rerun the standalone audit, and exercise the
lifting and corruption tests. See [the proof](../../notes/slack-eight.md).
