---
name: pacing
description: Compare observed spend against a uniform flight budget. Explicitly require budget and flight/as-of dates; do not infer contracted budget. Flag incomplete observed days; projected spend is a run-rate projection.
---

# Pacing

## When to use
Compare observed spend against a uniform flight budget. Explicitly require budget and flight/as-of dates; do not infer contracted budget. Flag incomplete observed days; projected spend is a run-rate projection.

## Execution
Call `run_analytics` with the GCS source path and `skill="pacing"`. Required columns: date, spend. Supply column mappings if source names differ. Use skill-scoped parameters.

## Response
Report computed metrics, source coverage, assumptions and any warnings. If status is not ok, explain why and request the missing data or parameters. Never invent metrics or expose raw identifiers.
