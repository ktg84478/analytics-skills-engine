# Archived — not executable through the active API or MCP registry

---
name: incrementality
description: Compare treatment and control at randomized unit grain with approximate normal 95% interval. Require at least 30 per arm and unique units. Never equate exposed versus unexposed observational comparisons with causal lift.
---

# Incrementality

## When to use
Compare treatment and control at randomized unit grain with approximate normal 95% interval. Require at least 30 per arm and unique units. Never equate exposed versus unexposed observational comparisons with causal lift.

## Execution
Call `run_analytics` with the GCS source path and `skill="incrementality"`. Required columns: unit_id, group, outcome. Supply column mappings if source names differ. Use skill-scoped parameters.

## Response
Report computed metrics, source coverage, assumptions and any warnings. If status is not ok, explain why and request the missing data or parameters. Never invent metrics or expose raw identifiers.
