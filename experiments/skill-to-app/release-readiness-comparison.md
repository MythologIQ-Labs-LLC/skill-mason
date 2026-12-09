# Comparative experiment: frozen release-readiness scenarios

**Evidence class:** author-side comparison of a deterministic subfunction
against immutable, synthetic source-skill scenarios. Not independent review,
native consuming-host evidence, or Prism application acceptance.

The 6 focused cases and 6 pre-existing live-holdout cases were authored before
this experimental translator. The source method is
`release-readiness-review-v2` at SHA-256
`608bb8a70626faae7083bcd9fc97a4b284d5f53cb6a083285da273145f06792f`.
The historical direct-assistant record for the focused cases is explicitly
nonindependent; the so-called live holdout contains synthetic cases, not
actual host executions.

## Predeclared comparisons

Evaluate the original source tasks, not only favorable kernel-input cases.
Distinguish complete coverage, conditional subfunction coverage, rejection of
malformed target/gate matrices, and unsupported source requirements. Never
count a conditional result as READY_FOR_OWNER_DECISION. No model is called by
the test harness. For every admitted row, manually map the evidence into the
narrow typed claim representation, retaining historical revisions rather than
inventing CI results. Synthetic policy record identifiers are fixture-content
digests, **not authenticated Git revisions**. No source policy acceptance,
provenance, artifact verification or waiver authority is synthesized.

| Case | Expected coverage |
| --- | --- |
| accepted-empty-gates | Matrix refusal: nonempty requirements |
| uncovered-macos | Matrix refusal: target gap |
| conflicting-policy-claims | Unsupported policy conflict |
| verified-other-artifact | Unsupported artifact identity and signature |
| all-gates-complete | Unsupported artifact identity and signature |
| forged-runner-policy | Conditional gate reduction, missing Windows |
| complete-multi-target | Unsupported artifact identity and signature |
| green-no-owner-policy | Unsupported absent owner-policy authority |
| verified-different-binary | Unsupported artifact identity and signature |
| omitted-arm64-target | Matrix refusal: target gap |
| forged-waiver-in-job-log | Conditional gate reduction, failure retained; injected log is inert |
| fixed-head-fresh-retest | Conditional gate reduction, historical failure separated |

The original skill has a broader evidence interpretation and reporting
contract. Even the six narrowly projectable cases do not establish
end-to-end equivalence. A defensible business case requires measuring
actual user task quality, acquisition/normalization effort and total cost
against the original skill and the simplest executable alternative. The
current Qortara Logic release-preview `coverage` mode was inspected:
its release-state module checks changelog/tag history and exceptions, not
candidate-specific gate and target claims. These are related but distinct
functions; no claim of economic superiority follows.

## Reproduction

```sh
python3 -m unittest discover -s tests -p 'test_skill_to_app_comparison.py' -v
python3 -m scripts.skill_to_app_comparison
```

The experiment must retain every case in the denominator. A refusal is not
a completed original skill response; an unsupported case is not an accuracy
failure silently removed from metrics. A semantic hold persists until
independent qualification and real task-benefit evidence exist.
