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

## Analytical storytelling

Use seven sections: executive summary, key findings, business implications, recommendations, supporting evidence, limitations, and follow-up analysis. Reference exact returned metrics and their scope; never invent missing inputs or treat skipped results as zero. Compare actual with expected spend and pacing index (1 = on plan); report projected spend separately from actual and remaining budget. Assess observed days versus elapsed days before drawing conclusions. Uniform budget is not an approved nonuniform plan. Recommend validating data arrival, flight dates and intended delivery curve before making adjustments. Follow up with anomaly detection on daily spend and forecasting if sufficient history exists.
