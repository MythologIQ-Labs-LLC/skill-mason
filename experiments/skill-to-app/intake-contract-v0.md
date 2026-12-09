# Experimental skill-to-app intake: qualification before compilation

**Status:** research prototype, not a product pivot or app. Owner direction is to
prove one complete vertical slice before modifying the repository's public README,
PRD, accepted architecture, or published product claims. See issue #100.

## Hypothesis and evaluation contract

A skill should **not** be sent to Prism simply because it is well written or
has a recognizable procedure. The first decision is whether there is a bounded,
valuable, testable application inside it. A source can also be useful as an
agent skill while being a poor app candidate.

Admission requires distinct evidence:
1. Exact complete source bytes and sufficient license/rights to inspect, modify,
   redistribute and execute the desired form, including nested dependencies.
2. Observable repeatable user job and baseline, plus a **measurable practical
   advantage** over keeping the original skill (not a developer preference).
3. An explicit input/output contract, error taxonomy, authority/host boundary,
   and preservation of all mandatory original safety/refusal conditions.
4. Per-action source traceability into **deterministic**, **inference-dependent**,
   or **unresolved**, without silently turning judgment into a rule.
5. External facts, oracle inputs, policy authenticity and trust roots have
   independently evidenced acquisition and verification.
6. Independent semantic adjudication, a correct-by-construction *scoped* spec,
   adversarial tests and original-vs-app comparisons on unseen tasks.

Any missing gate is **HOLD/NO BUILD**, not a scoring penalty that can be
compensated by good prose or a large corpus popularity score.

## Current executable surface

`scripts/skill_to_app_intake.py` is a **pure Python read-only screening
utility**. It accepts a bounded regular `procedure.json` or `SKILL.md`
as inert bytes and a **separately supplied exact SHA-256 pin**. It does not
run commands in the source, contact a model, fetch packages, or install an app.
It records structure, safe action digests, missing authorities and explicit
non-eligibility. **A caller-supplied SHA-256 identifies expected bytes but
does not authenticate the publisher or independently verify full package
closure**; both remain visible blocking findings.

`--proposal` is an optional author-origin morph hypothesis. The checker
requires complete ordered step coverage, an oracle for every proposed
deterministic step, a trace for **every** source stop condition, a stated
baseline/value hypothesis, and exact source-hash binding. No independent
review or rights claim may be asserted by this untrusted proposal. Invalid
or missing evidence fails closed.

```sh
python3 -m scripts.skill_to_app_intake \
  --source pilots/first-party/release-readiness-review-v2/procedure.json \
  --expected-sha256 608bb8a70626faae7083bcd9fc97a4b284d5f53cb6a083285da273145f06792f \
  --proposal experiments/skill-to-app/release-readiness-v2-morph-proposal.json
python3 -m unittest discover -s tests -p 'test_skill_to_app_intake.py' -v
```

The structured original source is recorded in the existing
`pilots/first-party/README.md` inventory at its immutable hash; that file
is *not* modified by this experiment. The morph proposal conservatively
classifies 7 of 12 actions as potentially deterministic, 3 as inference,
2 as unresolved; **one of eight refusal controls remains unresolved**.
This is **author-side decomposition only**, not independent semantic labels,
observed behavior, verified rights, or any Prism build. The required output is
`HOLD_NO_APP_BUILD` until those gaps are resolved through legitimate evidence.

## Explicit adversarial cases

- Exact file hash drift, duplicate JSON keys, oversized/binary/symlink source.
- Glossy Markdown that lacks reliable inputs, outputs, refusals or test oracles.
- All-inference tasks that have no declared deterministic kernel.
- Missing, duplicate or scrambled step mappings; missing/refashioned refusal.
- Deterministic-claimed operation without an observable expected output.
- Forged rights/independent-acceptance fields from an author proposal.
- Prompt-injection-like source text being executed rather than read as inert data.
- Repeated inspection producing byte-identical JSON receipts.

An executable screening check is **not** semantic fit certification.
Even a structurally complete plan emits `HOLD_NO_APP_BUILD`. That limit is
intentional, not an incomplete production gate being silently treated as GO.

## Next development priority

Before compiling any application, obtain an independently reviewed,
source-bound contract for the **smallest deterministic kernel**: exact-head
policy gate aggregation with a nonempty, complete owner-required gate set,
typed evidence states and explicit unknowns. Validate a real value case and
rights. Use the native, version-pinned Prism toolchain only once that contract
has cleared independent review. Differentially test the built kernel against
the original agent skill on unseen positive/negative/adversarial cases.
Record costs, omissions, false ready verdicts, review effort and residual
inference. Only after a usable application passes those tests should an
owner-approved new product ADR/README/PRD be proposed.

## Decision lanes (proposal-only)

- `HOLD_FOR_EXTRACTION`: source lacks a reviewed structured morph
  proposal (especially ordinary Markdown, for which numbered lines are not
  reliable policy, output or refusal definitions).
- `HOLD_FOR_REVIEW`: a structured proposal declares some potential
  deterministic operations, but its usefulness, independent semantics,
  origin, dependency closure, rights and release safety remain unverified.
- `NO_GO_CURRENT_PROPOSAL`: no deterministic core is declared at all.
  This declines the *current plan* for deterministic conversion, **not**
  the original skill or every conceivable future hybrid use case.

All paths refuse compilation. `NO_GO_CURRENT_MORPH_PROPOSAL` is not a
judgment of the skill's intrinsic quality. Missing evidence is not negative
performance evidence. Symlink and file-replacement checks now bind the
opened regular file to the pre-open file identity; SHA-256 is still checked
against a separately supplied pin and cannot authenticate a publisher.

## Release-gate claim reducer: source-driven corrections

The frozen release-readiness v2 case `fixed-head-fresh-retest` exposes a
material bug in the original reducer: mixing historical old-head failures
with current-head passes would hide the fresh candidate outcome behind a
generic multiple-attempt hold. Current-head observations are now evaluated
separately; historical counts, including failures, remain visible. Multiple
same-head observations remain unresolved absent an accepted selection rule.
Every receipt binds candidate and policy identifiers plus the canonical
SHA-256 of all claims, including historical observations and attempt IDs.
This is a claim identity, not verification of authenticity.

The existing first-party method remains the comparator. A signature or
artifact-provenance task cannot be squeezed into a CI gate claim reducer;
an apparently matching conditional disposition is not a complete source-skill
answer. Policy conflict and authority questions must remain outside this
kernel's claimed coverage.

## First-slice maturity prerequisite

Owner correction in #100 requires V1+ formal stable-reference qualification, complete standalone README, exact G5 ACCEPT_SCOPE and G6-G8 delivery evidence before considering application suitability. See `scripts/skill_to_app_maturity.py`, `stable-reference-evidence.json` and `mcp-auditor-fitness.md`. The screen compares the closed candidate descriptor against a separately selected byte-pinned register; a match is not authentication of package bytes, source rights, README quality, translation independence or permission to compile. The historical generic source preflight remains nonauthorizing. Scheduled Work Proof Auditor is excluded from the first slice; never equate a version header or generated ZIP with formal V1 qualification.
