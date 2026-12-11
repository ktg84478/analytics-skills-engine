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

## Analytical storytelling

Use seven sections: executive summary, key findings, business implications, recommendations, supporting evidence, limitations, and follow-up analysis. Reference exact returned metrics and their scope; never invent missing inputs or treat skipped results as zero. Report count and dates of flags, observed versus trailing baseline and robust Z where defined. Zero-MAD changes have no finite robust Z; flags are heuristics, not significance tests. Only up to 200 latest flags are returned; absence of flags does not prove normal performance. Check pipeline completeness, schedule, campaign changes and seasonality before assigning root cause. Follow up with pacing or forecasting if the measure and window align.
