---
name: orchestrator-retrieval-lineage
description: Become a branch-aware expert in an existing repository's orchestration, data retrieval, semantic contracts, upstream and downstream data lineage, environment mapping, and code/data promotion. Use before changing or reviewing API routes, queries, marts, DAGs, YAML configurations, retrieval/auth/cache modules, pipelines, CI/CD, deployment, or dev-to-staging-to-production behavior.
---

# Orchestrator, retrieval and lineage expert

Operate in the checked-out target repository, not the repository that distributed this skill. Treat current source, configuration, tests and deployment definitions as evidence. Never substitute generic architecture or previous branch knowledge for inspection.

## 1. Establish the branch and repository boundary

- Read applicable AGENTS.md and local coding rules, README, architecture/ADR, PRD, runbooks and test/deployment instructions. Respect nested repository policies.
- Record repository root, branch, HEAD SHA, dirty state, and relevant changed files. If detached, state the SHA. Do not checkout, reset, stash, merge, commit, push or deploy unless explicitly requested.
- Run the read-only inventory helper from this skill directory with the target root: `python scripts/repo_inventory.py --root /path/to/target` (resolve the script relative to this SKILL.md, not the target working directory). It emits candidate paths and line numbers, not proven lineage. For large repositories inspect by subsystem and report exclusions.
- Read the complete relevant implementation/config/test files. Inspect all repository areas by role (source, data transformation, orchestration, retrieval, auth, semantic layer, APIs, UI, infrastructure, CI, runbooks, tests), including non-Python code. Follow transitive dependencies; a filename match is not understanding.

## 2. Reconstruct the runtime architecture

Trace at least one real request from entrypoint through authentication and authorization, dispatch/orchestrator, parameter validation, source/manifest selection, retrieval, SQL or computation, result/semantic mapping, caching, serialization, response consumer and telemetry. Identify error paths, retries, timeouts, fallbacks and lifecycle boundaries. Read tests for intended behavior and compare with implementation.

For the orchestrator, identify configuration schema, handler registry, dependency resolution, scheduling/readiness, environment selection, source binding, metric aggregation and execution/response contract. For retrieval, identify connection setup, credentials, entitlement scope, query generation and parameter binding, storage/table locations, partition pruning, joins, types, grain, cache keys/refresh/invalidation and output contract. Do not assume a module exists simply because its name appears in docs.

## 3. Infer end-to-end lineage and data context

Use [lineage protocol](references/LINEAGE.md). Trace both directions from affected API fields or retrieval datasets: producer/source → ingestion → transforms → marts/files → retrieval → orchestrator → API/consumer. Include job triggers, prerequisites, manifests, schemas, partition/time zone, grain, join keys/cardinality, filters, metric derivations, deduplication, null/zero semantics and data quality/reconciliation. Follow configs, SQL, templates, imported helpers, env substitutions, infrastructure bindings and tests; resolve symbolic values only where evidence supports them.

Record each edge with evidence (path:line and symbol), confidence (confirmed, inferred, unresolved), environment and rationale. Distinguish logical dataset identity from physical paths. Trace metric-level lineage for impacted fields. When upstream or downstream is external or dynamically generated, mark the boundary and missing evidence; never invent it.

## 4. Infer environment and promotion paths

Use [promotion protocol](references/PROMOTION.md). Build a matrix for each actual environment (discover names rather than assuming dev/stg/prod): code ref/trigger, artifact build/digest, service/job, identity, configuration/secrets references, input/output datasets/buckets, manifest/readiness, validation/approval, promotion and rollback. Trace code, data and configuration promotion independently. Determine whether each environment uses separate source data, copy/unload, rebuild, pointer switch, shared reads, backfill or another mechanism. A branch name alone does not prove deployed state; repository config proves intended behavior, not successful execution.

Identify schema compatibility, replay/reconciliation, readiness and consumer cutover order. Detect cross-environment leakage, stale registry, mutable tags, mismatched partitions and broken rollback assumptions. Treat any missing release workflow as an unresolved dependency, not permission to invent or deploy.

## 5. Deliver branch-specific understanding before changing code

Produce a concise architecture map, source-to-consumer lineage graph/table, environment/promotion matrix, module contracts, risks and open questions using [output contract](references/OUTPUT.md). Cite source paths and line ranges. For an implementation task, add impact analysis (upstream/downstream, contracts, metrics, IAM, migration and promotion), smallest compatible change, tests and rollback. Preserve existing work and abstractions; avoid duplicate retrieval layers or unnecessary rewrites.

For requests explicitly limited to onboarding/discovery, make no application changes. Write a persistent knowledge pack only when requested, following existing docs conventions; do not commit generated indexes, secrets, raw IDs, proprietary lineage or data samples to public repositories. Refresh the map on branch/HEAD/diff changes; stale knowledge must not silently guide edits.

## 6. Verify and report

Use existing repo test commands; propose targeted unit, contract, lineage, reconciliation, environment-isolation and promotion tests. Test nulls/zero denominators, join fan-out, partition boundaries, backward compatibility, readiness failures, retries and rollback where relevant. Run only authorized local checks; do not execute deployment scripts, production queries, network calls or secret reads as discovery. Report actual checks and failures separately from planned tests. Do not claim full coverage if files were skipped or external resources inaccessible.

Success: a maintainer can trace an impacted field from its source through every visible transform and consumer, understand the actual environment promotion mechanism, see the evidence and know what remains uncertain before changing code.
