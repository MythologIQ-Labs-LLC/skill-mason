# RFC-0002: Skill-to-application translation and qualification

**Status: PROPOSED / EXPERIMENT PAUSED (2026-12-09).**
Owner approved investigation, then requested a fully documented stopping point.
This is not acceptance of a replacement product architecture or permission
to compile, merge, publish, deploy, or resume development unattended.
Decision owner: project owner under [GOVERNANCE.md](../GOVERNANCE.md).
Tracking: [#100](https://github.com/MythologIQ-Labs-LLC/skill-mason/issues/100),
[draft #101](https://github.com/MythologIQ-Labs-LLC/skill-mason/pull/101).
Qualified experimental code checkpoint: `dc9d4619ef97e92689e2227080c0cf6d40302e58`.
Unchanged main: `ebd88c4122757346be04117caded0217127c2122`.

## 1. Problem and architectural hypothesis

The previous hypothesis was deterministic assembly of agent skills from a
fixed corpus. Retrieval experiments recorded a material semantic
generalization gap. Deterministic programs can express large input spaces,
but assembling finite recipes does not guarantee semantic fit to arbitrary
requests. Reverse the direction: start from developed procedural expertise,
use bounded inference to refine its meaning into a reviewable contract, and
compile only behavior that admits trustworthy executable semantics.

**Qualification before translation.** Rejecting an unsuitable candidate is
a successful result. An excellent skill need not become an app. Prefer the
original skill or existing executable when a replacement adds no measured
value. The first pilot uses formally released V1+ source skills with a complete
standalone README and independently recorded lifecycle acceptance and delivery.
Do not promote immature upstream sources to make them eligible. Skillz remains
a passive, independently governed source; this proposal introduces no upstream
writes. Any future equivalent maturity policy for external publishers requires
review; G0–G8 is a first-party pilot constraint, not a universal license rule.

Non-goals: general natural-language understanding without inference, converting
every skill, automatic installation, a broad app store, substituting an
unproved heuristic for a judgment, or public product migration before acceptance.

## 2. Proposed system shape

```mermaid
flowchart TD
  S[Released skill package and assets] --> Q[Source identity, rights and maturity]
  Q --> F[Suitability and value assessment]
  F --> M[Bounded probabilistic morph proposal]
  M --> R[Independent semantic review and owner authority]
  R --> C[Freeze typed executable contract]
  C --> P[Version-pinned Prism or qualified target]
  P --> V[Build, proof and artifact replay]
  V --> B[Comparative behavioral qualification]
  B --> O[Owner decision and publication]
  Q --> H[Hold or refuse]
  F --> H
  R --> H
  V --> H
  B --> H
  C --> I[Explicit residual inference contract if needed]
  I --> P
```

This is an author-authored architectural reconstruction of the agreed intent,
not a pixel-for-pixel copy of the owner's supplied diagram. The owner supplied
a visual design reference in the Dec 9 conversation and requested its retention.
The exact attachment bytes were unavailable to the repository tools at this
checkpoint. No original image is claimed saved. Preserve it unchanged in
`experiments/skill-to-app/architecture-reference.png` (or its actual file
format) when bytes are available; update the asset reference and record its
SHA-256. A design reference does not override this RFC or an accepted ADR.

### Component boundaries and interfaces

| Component | Input / output | Current status and trust boundary |
| --- | --- | --- |
| Source acquisition | Released package, exact source commit/tree/archive digest -> bounded immutable snapshot | Exact MCP Auditor archive read and nine member digests matched; general acquisition not built. Host protects filesystem stability. |
| Maturity screen | Closed candidate descriptor and separately selected pinned evidence register -> matching stable-reference or hold/refusal | Implemented in [maturity screen](../scripts/skill_to_app_maturity.py); not authenticating publisher, reviewer, rights, file modes or README completeness. |
| Structural intake | Inert SKILL.md or structured procedure + source SHA-256 -> inventory and deficiencies | Implemented in [intake](../scripts/skill_to_app_intake.py). Markdown structure is not semantic extraction; no source execution or network. |
| Fitness/value assessment | Source scope, rights, workflow recurrence, alternatives, testable outcomes -> accept for review, hold or reject | Partly experimental, author assessments and frozen comparisons; no calibrated universal score or automatic admission. |
| Morph | Source-bound instructions and constraints -> proposed typed contract with traceable steps, unresolved decisions and refusals | Structured proposal validation implemented; inference-based morphing engine not implemented. Model output is untrusted. |
| Contract review | Proposed IR, rights/authority receipts, independent reviewer findings -> owner-selected immutable candidate | Not implemented as a trusted gate. A schema match cannot self-certify review or authorize compilation. |
| Target lowering | Reviewed deterministic contract -> registered LexLean model, claims, scenarios and vectors, or explicitly approved alternative | Not implemented. No native toolchain installed or qualified for this slice. |
| Build and verification | Exact target/toolchain/source pins -> compiled artifact, proof receipts, typed negative controls | NOT_RUN for this experiment. Proofs establish stated theorems under declared axioms only. |
| Comparative acceptance | Original skill/executable, target artifact, frozen cases and unseen tasks -> measured behavior, costs and limitations | Source-only baseline executed. Target comparison, actual host acceptance and value unestablished. |
| Delivery | Verified candidate and independent review, owner authorization -> governed release | Not implemented or authorized. No automatic publication or installation. |

The standalone Python experiments are research instruments, not an integrated
translator, hidden implementation of Prism behavior, or accepted product
runtime. No service, database, agent harness, compiler plug-in, or new public
UI is justified until the first complete vertical slice proves value.

### Data and execution contracts

The reviewed intermediate contract must include source package and asset
identities, rights and authority evidence references, bounded typed inputs
and outputs, action-to-source mapping, pre/postconditions, error taxonomy,
ordering/state transitions, invariants, explicit refusal cases, test oracles,
side effects and permission boundaries, and residual inference interfaces.
Unknown fields must remain unknown, never guessed defaults that produce
success. Preserve source semantics and required safety restrictions transitively.
A compiler may lower only the frozen reviewed contract. Inference is allowed
during authoring/refinement, never silently inside a deterministic target.

A deterministic application computes over bounded typed inputs without model
calls, ambient timestamps, unpinned dependencies or hidden fallback behavior.
A hybrid application explicitly separates a deterministic core from a residual
inference function with typed inputs/results, authority, validation/refusal,
resource limits and failure propagation. It must be labeled hybrid rather than
advertised as fully deterministic. Any nonrepresentable essential outcome,
unresolved safety boundary or missing oracle yields HOLD or NO-GO.
Verdant is a possible future morphing/supporting component, not an approved
dependency or target. No external component is selected without observed
incremental benefit and source/toolchain qualification.

## 3. Noncompensable admission and evidence policy

1. Establish complete stable-source identity, allowed rights, applicable
   lifecycle receipts and documentation. Pin trusted evidence independently.
2. Establish real repeated user need and a baseline against the original
   skill and simplest existing executable alternative. State falsifiable
   value hypothesis before adding a compiler.
3. Map each essential action, input, output and safeguard to deterministic,
   inference-dependent, or unresolved behavior with a source pointer and oracle.
4. Independently review semantic coverage, authority, security and claims;
   freeze exact reviewed contract only after applicable owner decision.
5. Select one actually supported, pinned target route; execute reference
   gates and planted negative controls before relying on its guarantees.
6. Build the model-governed artifact, validate all obligations, replay
   acceptance vectors and independently compare with source behavior.
7. Measure real user value and actual host behavior, including failures,
   refusals, cost, latency, review effort and residual inference. No change
   to public identity before the complete slice and explicit owner decision.

States are distinct: malformed input REFUSED; insufficient maturity HOLD_MATURITY;
source needs extraction HOLD_FOR_EXTRACTION; plausible unreviewed proposal
HOLD_FOR_REVIEW; no deterministic core in current proposal
NO_GO_CURRENT_MORPH_PROPOSAL; missing mandatory evidence HOLD_NO_APP_BUILD.
A recorded stable-reference match is not a build authorization. A rejection
of one morph plan is not an intrinsic judgment on the original skill.
No weighted score can compensate for missing rights, mandatory safeguards,
trusted authority, source fidelity or acceptance evidence.

## 4. Security, provenance and governance

- Treat source text, assets, logs, JSON, and inference outputs as inert
  untrusted data. Never execute their embedded commands or install dependencies
  based on source instructions. Limit bytes, depth, members and resource use.
- Distinguish expected hashes from authentic origins; a caller-selected pin
  identifies bytes but does not establish publisher authority or reviewer
  independence. Verify complete package membership and applicable rights.
  Git blob framing uses a NUL separator; verify against independent Git vectors.
- The approved reference archive is fetched and checked before its explicitly
  reviewed offline test script is executed. That exception is not permission
  to run arbitrary imported source. No secrets, model credentials, or live
  host calls in the experiment; no source submission to hosted provers.
- Use stable isolated snapshots for mutable trees; local lexical symlink and
  file identity checks do not prove race-free filesystem isolation. Archive
  checking uses the same bytes as extraction. File-mode authentication is
  not established.
- Separate computed results from observations and authenticated evidence.
  Never infer permission, identity, cause, host behavior or release readiness
  from an input label or green check. Report failures without overwriting
  evidence. Require owner acceptance and applicable actual repository controls.
- Preserve root Qortara governance, canonical architecture-owner register,
  Security policy and runtime-owned Shadow/ledger. Do not manufacture
  lifecycle events or claim native Qortara checks without running them.

## 5. Candidate decisions and empirical baseline

| Candidate | Decision and evidence |
| --- | --- |
| Release Readiness Review v2 | Current full-source translation NO-GO. Author-mapped 12 actions: 7 potential deterministic, 3 inference, 2 unresolved; 1 of 8 refusals unresolved. Frozen 12 scenarios: 3 conditional computations, 3 structural refusals, 6 unsupported; 0 complete source tasks demonstrated by kernel. Preserve research and conditional claim reducer; no release authority. |
| Scheduled Work Proof Auditor | EXCLUDED_FIRST_SLICE. Three-member snapshot with v1.1.0 metadata and generated reference ZIP lacks standalone README and formal exact lifecycle completion. Do not confuse version with release. |
| MCP Tool Surface Auditor v1.0.0 | Preferred feasibility candidate, HOLD for incremental value and native translation. Exact stable reference package, nine members, MIT, full README, recorded G5/G8 acceptance. Existing comparator is already deterministic; duplication is a real economic objection. Native/live scope unqualified. |

MCP source commit `fdfbbe3a45a9acdfb21c5d0918671356e552aa96`,
tree `080ec97a4325e98b3adf47cb5f6462455d5100cc`, canonical ZIP SHA-256
`ba80b8153ce33b6ec4410e3509c6cca58632e85fa8c2f1336addf5a17a90da51`.
[G5 acceptance](https://github.com/Knapp-Kevin/skillz/issues/1097#issuecomment-7420123245)
and [G7/G8 delivery](https://github.com/Knapp-Kevin/skillz/issues/1097#issuecomment-7420288210)
apply to that stable portable reference scope; catalog flag reconciliation
remains outstanding. Prior qualification is not independent review of this
experiment.

At code checkpoint `dc9d4619ef97e92689e2227080c0cf6d40302e58`, eight hosted checks passed, including all
57 experimental Python test methods within the 573-method repository suite.
[Source-oracle run](https://github.com/MythologIQ-Labs-LLC/skill-mason/actions/runs/48392378887)
downloaded the actual release, matched ZIP digest and all nine members,
executed 107 original regression methods, and matched 11,664/11,664
author-designed finite expectations (1,296 cases times nine integrity
conditions). No discrepancy was observed within that finite domain.
[Original failed run](https://github.com/MythologIQ-Labs-LLC/skill-mason/actions/runs/48392180630)
caught the experiment's Git blob framing bug; correction retained an
independent known Git-object regression. This is a meaningful source
baseline, not a proof, compiled-target result or independent host outcome.
See [checkpoint receipt](../experiments/skill-to-app/freeze-checkpoint-20261209.md).

### First-slice acceptance obligations

Translate all normalized input admission, schema versions, completeness,
pagination, scoped time/binding, literal names and canonical schema
comparison, decision/report behavior, CLI exit codes and refusal semantics.
A three-Boolean reducer alone is inadequate. For admitted captures: invalid
global comparability suppresses differences; known differences survive
unrelated schema gaps; absence of differences with incomplete schema
coverage cannot establish parity. Malformed input refuses. All authority,
fault and authentication assertions remain false. See
[translation contract](../experiments/skill-to-app/mcp-auditor-translation-contract.md).

Compare a real generated application against the full source suite and the
11,664-case matrix, preserve exact expected outputs and scope differences,
then add genuinely unseen adversarial tasks and observed user outcomes.
Require complete essential-outcome coverage, zero known safeguard regressions,
explicit refusal preservation, traceable model claims, actual proof/build/
replay evidence and repeatable outputs. Define any permitted output shape
differences before testing. Measure deployment/portability or incremental
assurance benefit relative to the existing Python script, including total
build/maintenance/capture cost. Do not count the tests already passed by the
baseline as evidence that the translation improved it. If value or feasibility
fails, retain the original comparator and record NO-GO instead of building
a duplicate.

## 6. Target qualification and migration boundary

The currently accepted [ADR-0003](adr/0003-prism-application-adoption.md)
is nested Prism adoption for the existing product, not authorization of this
pivot. Preserve it, [RFC-0001](RFC-0001-prism-feasibility.md), ADR-0001,
ADR-0004, PRD, public README, current pipeline and published access surfaces.

Historical Route A: template
`b64cc73c94773ed5bcc9d0549b1ae2c836fa1e0b`, SDK digest
`sha256:3dfa5f7284ace57c08bfe8d2effe2e08ab41da1a53f5820d48cccd498bd528c3`;
prior verified reference run, not current adoption. Contemporary template
`7bac617a78a1f8cf8a855409400baa0d76dd3f7d` documents template/2 and a
different in-process prism-code route; SOURCE_INSPECTED only. Local npm
resolution EAI_AGAIN and absent compiler/toolchain prevent a native build.
Do not mix routes or use mutable latest or unapproved hosted verification.
When resumed, qualify the actual released package version, integrity,
local command/help, reference acceptance, mutation refusals, lock/policy,
no unwanted egress and native proof/replay contract. Record trust root and
limitations; no automatic repin. Toolchain qualification is necessary,
not sufficient evidence of value.

After successful slice, propose explicit supersession/migration with owner
decision, architecture register, dependent UI/docs, stale tests and
qualification consequences. Retain history. Until then there is no
migration, no accepted new ADR, no source/runtime change on main, no
public product rename or claims.

## 7. Pause and restart conditions

Frozen development lane: draft PR #101; issue #100 remains open.
Do not start new experiments, CI reruns, app builds or candidate development
without resumed owner direction. Normal CI caused by this documentation
checkpoint may complete; no background work is promised. No merge merely
because the experimental code was green.

Resume in this order:
- Recheck exact branch/base, source release and applicable rights/acceptance.
- Independently review complete source-to-contract mapping and incremental
  value hypothesis. Resolve catalog/reviewer/authority evidence limitations.
- Qualify a pinned available Prism route in a separately approved environment.
- If still justified, implement the smallest full useful native vertical slice,
  not another stand-in. Execute proof and negative controls and source/target
  differential evaluation. Measure operational value and actual host outcomes.
- Obtain explicit owner decision before public migration. If any essential
  gate cannot be established, preserve HOLD or record NO-GO.

Detailed evidence, prior experiments, executable paths and restart commands
are routed by the checkpoint receipt. The owner-supplied design image must
be retained unchanged when its original attachment bytes are available.
