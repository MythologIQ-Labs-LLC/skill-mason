# MCP Tool Surface Auditor: exact stable-reference fitness review

Status: stable-reference identity matched; translation fitness HOLD.
Source: Knapp-Kevin/skillz at fdfbbe3a45a9acdfb21c5d0918671356e552aa96, package 080ec97a4325e98b3adf47cb5f6462455d5100cc.
Nine regular members, MIT license, README, SKILL, acceptance cases, three
fictional fixtures, existing offline comparator and 107 regression methods.
G5 ACCEPT_SCOPE and G6-G8 receipts in stable-reference-evidence.json match
this exact package; the historical public release API reports the published
asset and digest. This is author-side readback of an earlier independent
qualification, not independent review of our translation or a new execution.

The publication catalog still conservatively labels this source needs-re-review.
The recorded G5/G8 receipts apply to this exact tree, but do not silently
repair catalog metadata or imply native/live acceptance.

## Source semantics and falsification

The existing implementation is already a pure Python stdlib comparator over
sanitized normalized claims. It does not authenticate inputs, access MCP or
assign fault. A translated application must not weaken these boundaries.

| Source behavior | Potential target | Noncompensable negative control |
| --- | --- | --- |
| Closed bounded JSON, depth and duplicate rejection | Parser / admission | Duplicate names, malformed schemas or pages, excess limits: CAPTURE_HOLD |
| Three stage revision/context/completeness and page-chain consistency | Typed capture validation | Incomplete or mixed captures suppress all differences |
| Scoped timestamps and separate expected binding | Exact, supplied-scope constraint check | Wrong observer, future/stale/page-order violation: no parity |
| Literal name and canonical schema digest comparison | Deterministic set/digest comparison | Unknown schema is not an empty schema |
| Difference/status classification | Bounded decision kernel | Equal names with unavailable schema cannot establish parity |
| Diagnostic requests | Deterministic fixed category order | No causal attribution or action authorization |
| Host observation, privacy, authorization | External authority / residual workflow | Never infer transport observation, actual time, or permission from claims |

### Counterfactual value of Prism

The original has a substantial test oracle, including an existing exhaustive
1,296-case two-name comparison. Merely compiling the status reducer would
replicate a tiny function and omit the difficult input/capture integrity
conditions. A genuinely useful proof-bearing alternative would have to
establish end-to-end invariants over validated capture state and preserve
the real comparator's output and refusal semantics.

Candidate proof claims for a separately reviewed morph contract:

- no observed differences if global capture integrity is not established;
- no structural parity from incomplete schema coverage;
- a genuine known difference remains a difference when only unrelated
  schema coverage is incomplete;
- no label or computed state grants authorization or assigns product fault.

These are proposed claims, not Lean theorems or verified Prism artifacts.
The installed environment has Node/npm but no prism-code, Lean or Qortara
CLI; GitHub DNS is unavailable from the local sandbox. No native compile
was attempted and no baseline run was fabricated. Existing G5/G8 evidence
is historical and applies only to the source package.

## Decision

HOLD for comparative feasibility; NO-GO for replacing the whole skill with
a superficial status reducer. The measurable advantage must be incremental
assurance or deployment/portability over the already-functional Python
baseline, with complete refusal preservation. If no advantage is supported,
retain the original skill. Do not add a second implementation to production.
Do not change upstream Skillz or the Skill Mason README/PRD.

The initial selection gate now checks the exact separately pinned
stable-reference evidence register before an admitted package proceeds to
semantic/economic fit assessment. It cannot authenticate caller-supplied
pins, establish README quality merely by filename, or grant build authority.

The maturity test now uses the actual excluded Scheduled Work Proof Auditor descriptor from the Dec 9 reference snapshot, not just a hypothetical old-version package. The optional local snapshot check compares every expected regular member's byte size and Git blob digest and rejects missing, unexpected, changed, or symlinked members. It does not execute source files or assert an authenticated immutable snapshot or file modes. Omit the snapshot only for metadata triage; no source-byte qualification is claimed in that mode. The test supplies synthetic local bytes, not the actual downloaded release ZIP.
