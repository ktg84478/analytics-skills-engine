# Lineage protocol

## Evidence model

Use a graph of nodes (source, ingestion job, transformation, logical dataset, physical table/object/prefix, query, semantic metric, endpoint, consumer) and directed edges (reads, writes, transforms, derives, serves, triggers, depends_on). For each node record logical name, physical identifier or symbolic expression, environment, owner if evidenced, grain, keys, schema, partitions/time zone, freshness, and source references. For each edge record producer, consumer, operation, evidence path:line/symbol, confidence and missing information.

- Confirmed: a literal binding or traceable symbol/config substitution demonstrably connects both ends in this branch.
- Inferred: evidence supports a candidate link but runtime values, external configuration, dynamic SQL or one endpoint is missing. Explain inference and how to validate.
- Unresolved: no supported link; identify missing producer/consumer/config/access.
- Contradicted: docs and executable config disagree; cite both and flag. Never promote inferred to confirmed without evidence.

## Discovery checklist

1. Enumerate entrypoints, router registrations, DAG/jobs, event and schedule config, functions, containers, deployment manifests, CI, SQL/Dataform/dbt models, schemas, YAML, infrastructure and tests.
2. Trace actual source resolution: static SQL FROM/JOIN, query templates, macros/ref/source, BigQuery project/dataset/table, GCS prefixes, parquet globs, external tables, APIs, environment variables, Secret Manager references (names only), connection/session config.
3. Trace writes and transforms: CTAS/INSERT/MERGE/export/unload, materialization, partitioning, deduplication, filters, aggregation, join keys/cardinality, temporal semantics, reconciliation and quality tests. Follow generated SQL back to template and parameters. Record producer ordering and readiness.
4. Trace downstream consumers: retrieval handlers, cached marts, orchestration registry, API payload, semantic metric mapping, reporting components, exports and other jobs. Search references to logical and physical names, functions and config keys. Follow imports and call sites until repo boundaries are reached.
5. For each requested metric, produce a field-level chain: source columns → formula/transforms → aggregation grain and distinct keys → null/zero behavior → API field → consumer. Identify cost/performance concerns such as cross-partition joins, non-1:1 joins, missing filters, unbounded reads and cache invalidation.
6. Verify with tests and schema/contract docs; label external resources and dynamic values not visible in this checkout. Static evidence is not evidence of actual cloud execution, row counts or freshness.

## Data checks

Identify whether a dataset represents delivered events, aggregated facts, conversion paths, experiment assignments or forecasts; don't assume interchangeability. For reach, preserve household identity, exposure/channel definition, campaign and time scope; don't imply causal lift from delivery. For additive metrics, verify grain and join fan-out before summing. Ratios must be recomputed from additive numerators/denominators rather than averaging precomputed ratios unless explicitly intended.

A physical location may differ by environment or runtime parameter. Preserve expressions as expressions until resolved. Never access or print secret values or raw records in discovery.
