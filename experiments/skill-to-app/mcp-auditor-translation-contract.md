# Source-bound translation contract: MCP Tool Surface Auditor

Status: experimental specification, not a native Prism model or accepted application.
The exact published nine-file package at tree 080ec97a4325e98b3adf47cb5f6462455d5100cc
is the behavioral oracle. Existing source SHA and G5/G8 evidence are in
stable-reference-evidence.json. No source was changed.

## Required semantics

Input is a caller-authorized sanitized normalized capture, with closed schemas,
bounded bytes/nesting, stage/revision/context, explicit completeness, pagination,
schema fingerprint and caller-supplied scope/age. It is not an endpoint or an
authenticated attestation. Malformed input must refuse, not become parity.
A complete implementation must preserve the entire existing comparator and
its CLI, including the separate expected-binding contract. A small finite
model cannot stand in for JSON admission, canonical digest equivalence,
timestamp/calendar conversion, cache semantics, or actual evidence collection.

On a well-formed normalized capture, define global comparability C as the
conjunction of all source integrity requirements: observed complete stages,
same claimed revision and principal, complete acyclic pagination, consistent
cache scope and time window; for schema 3, matched scope and freshness.
Define D as the set of literal downstream presence differences and known
shared-name schema differences at the two adjacent boundaries. Define G
as a host schema-coverage gap. Then:

- not C -> INCONCLUSIVE with empty observed differences;
- C and nonempty D -> OBSERVED_DIFFERENCE, even if G;
- C and empty D and G -> INCONCLUSIVE;
- C and empty D and not G -> OBSERVED_PARITY.

These obligations constrain the full source-to-model translation, not just
an independently supplied three-bit reducer. Every normalized input field
needed to derive C, D and G must be traced into the model or explicit
validated external dependency; no trust elevation may occur in adapters.
All authentication/host-observation/fault/authority flags remain false.

## Executable falsification basis

The branch-only source-oracle workflow fetches the exact public archive
and verifies its published SHA-256 and all nine expected source member
sizes and Git blob identities before executing the reviewed offline
Python comparator. It runs the original 107-method suite and an
additional finite synthetic matrix: 1,296 presence/schema combinations
crossed with nine integrity conditions (11,664 cases), with independently
written expected status and precise name/boundary/finding sets. This is
author-created expected behavior, not an independent reviewer, a universal
proof or a comparison to a compiled target. The same finite basis should
be applied to a future executable candidate. Record mismatches rather
than rewriting expectations after viewing outputs.

## Prism source gate

Existing Route A is governed at template b64cc73c... and SDK image
3dfa5f7284ac...; its past qualification does not establish current build
availability. Current template 7bac617a78a1f8cf8a855409400baa0d76dd3f7d
README.md, AGENTS.md, model/ids.toml and app/src/Contract.lex.tex document
template/2, in-process prism-code and named Lean theorems. The older lock
and build workflow are absent at that revision. This is material route
drift, SOURCE_INSPECTED only. Local availability probe found Node/npm
but no prism-code, prismpm, lexlean, Lean, Lake, Docker or just. npm registry
resolution returned EAI_AGAIN; the exact released compiler version and
integrity were not independently resolved or run. Do not repin accepted
architecture, execute mutable latest, send source to hosted services, or
claim the proposed obligations as proved. Native compiler remains HOLD
until one version-pinned route is qualified and the translation and value
case reviewed. A portable Python oracle is not a Prism substitute.

No new product promise, publication, or merge. Remove the branch-only
source-oracle workflow before any eventual accepted merge unless separately
approved as a retained qualification gate.
