# Knowledge pack and change-impact template

Use the repository's existing documentation conventions. Unless requested, return this summary in the conversation rather than creating files. When asked to persist, suggested paths under docs/repo-context/ are ARCHITECTURE.md, DATA_LINEAGE.md, PROMOTION.md, MODULE_CONTRACTS.md and OPEN_QUESTIONS.md. Do not publish proprietary maps to a separate/public repository.

## Context snapshot

Repository root, checked-out branch, HEAD SHA, dirty/changed files, scan date, scope, inspected files/areas, exclusions, external boundaries. Report coverage as inspected versus discovered; do not claim entire-repo mastery if coverage is incomplete.

## Architecture

Mermaid or plain-text diagram; actual entrypoints, call sequence, handlers, dependencies, auth/entitlements, caching, errors and consumers. Cite file:line or symbol.

## Lineage

| Logical source | Transformation | Destination/consumer | Grain / keys / time | Environment | Evidence | Confidence |
|---|---|---|---|---|---|---|

For metrics also include raw fields, formula, aggregation, null/zero and reconciliation. Provide graph edges in direction of data flow. Explicitly state unresolved external bindings and contradictions.

## Promotion

| Environment | Trigger/ref | Artifact/service/job | Input/output data | Identity/config | Readiness/QA | Activation/rollback | Evidence/confidence |
|---|---|---|---|---|---|---|---|

Separate code, data and configuration transitions. Distinguish configured intended state from verified deployment.

## Change impact (when requested)

Business requirement; impacted source/transform/retrieval/orchestrator/API/consumer; proposed change; compatible contracts; migration/backfill; authorization and performance risk; test matrix; deployment and rollback order; actual verification results; unresolved dependencies. List concrete paths and symbols. No unrequested edits or deployments.

## Refresh rule

Before a subsequent task, compare current HEAD and dirty changes with snapshot. Re-read changed modules/config and their transitive neighbors; refresh affected edges and promotion mappings. Revalidate external assumptions rather than copying stale context.
