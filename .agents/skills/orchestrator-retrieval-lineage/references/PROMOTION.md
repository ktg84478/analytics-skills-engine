# Code, data and configuration promotion protocol

Discover actual environment names from deployment configs, IaC, service definitions and CI/CD workflows. Read triggers, branch filters, artifacts, variables, service accounts, environment protections, approval gates, job schedules, bucket/table bindings and runbooks. Inspect test and migration scripts. Do not run them as part of discovery.

Build three independent promotion chains:

1. **Code:** branch/PR → CI → build artifact/image digest → deploy target/revision → traffic or schedule activation → smoke tests → rollback. Distinguish build-once promotion from rebuild-per-env; record whether actually evidenced or merely intended.
2. **Data:** upstream source → load/unload/transform → physical destination → partition/manifest/readiness → reconciliation/QA → consumer pointer/cutover. Identify separate environment data, copies, shared reads, rebuilds, backfills and retention. Trace late arriving or reconciled records and readiness triggers if present. No assumption that a Git merge promotes data.
3. **Configuration:** versioned schema/registry/metric definitions → environment values → validation → rollout → cache refresh → rollback. Trace environment substitutions and compatibility with code and data versions.

For each environment record: source ref/trigger, artifact identity, runtime services/jobs, logical and physical input/output locations, configuration reference, identity/entitlements, validation, readiness, approvals, activation/cutover, rollback, and evidence/confidence. Use symbolic unresolved values rather than guessed names. Document whether the environment is defined, deployed (requires runtime evidence), or unverified.

Flag: prod read/write from nonprod, shared credentials, mutable tags, schema changes before consumers are ready, missing backfill/reconciliation, incomplete manifest, mismatched partition/time zone, cache using stale data, permissions differing across environments, rollback that restores code but not compatible data/config.

If proposing a change, document promotion order, compatibility window, migration/backfill, smoke/reconciliation queries to be reviewed, consumer verification, rollback criteria and owners only when evidenced. Never promote or deploy without explicit authorization; approval and actual execution are separate from repository intent.
