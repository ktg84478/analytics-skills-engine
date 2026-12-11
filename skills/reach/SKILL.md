---
name: reach
description: Deduplicate households per channel; calculate union, exclusive reach, pairwise overlap, incremental reach and Jaccard. Percent metrics are fractions (0–1 except baseline-relative increment can exceed 1). Treat HHID as opaque; never expose identifiers.
---

# Reach

## When to use
Deduplicate households per channel; calculate union, exclusive reach, pairwise overlap, incremental reach and Jaccard. Percent metrics are fractions (0–1 except baseline-relative increment can exceed 1). Treat HHID as opaque; never expose identifiers.

## Execution
Call `run_analytics` with the GCS source path and `skill="reach"`. Required columns: hhid, channel. Supply column mappings if source names differ. Use skill-scoped parameters.

## Response
Report computed metrics, source coverage, assumptions and any warnings. If status is not ok, explain why and request the missing data or parameters. Never invent metrics or expose raw identifiers.
