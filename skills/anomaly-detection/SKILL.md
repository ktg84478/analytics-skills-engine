---
name: anomaly-detection
description: Flag daily deviations from trailing median using MAD; no current-day leakage. Zero MAD changes are separate unscored flags. Investigate data completeness before claiming business incidents.
---

# Anomaly Detection

## When to use
Flag daily deviations from trailing median using MAD; no current-day leakage. Zero MAD changes are separate unscored flags. Investigate data completeness before claiming business incidents.

## Execution
Call `run_analytics` with the GCS source path and `skill="anomaly-detection"`. Required columns: date, value. Supply column mappings if source names differ. Use skill-scoped parameters.

## Response
Report computed metrics, source coverage, assumptions and any warnings. If status is not ok, explain why and request the missing data or parameters. Never invent metrics or expose raw identifiers.
