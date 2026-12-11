---
name: forecasting
description: Aggregate daily values; compare weekly seasonal naive and last-value baselines on a 14-day one-step holdout. Require 28 contiguous observations; do not claim calibrated prediction intervals.
---

# Forecasting

## When to use
Aggregate daily values; compare weekly seasonal naive and last-value baselines on a 14-day one-step holdout. Require 28 contiguous observations; do not claim calibrated prediction intervals.

## Execution
Call `run_analytics` with the GCS source path and `skill="forecasting"`. Required columns: date, value. Supply column mappings if source names differ. Use skill-scoped parameters.

## Response
Report computed metrics, source coverage, assumptions and any warnings. If status is not ok, explain why and request the missing data or parameters. Never invent metrics or expose raw identifiers.

## Analytical storytelling

Use seven sections: executive summary, key findings, business implications, recommendations, supporting evidence, limitations, and follow-up analysis. Reference exact returned metrics and their scope; never invent missing inputs or treat skipped results as zero. Identify the selected baseline, both holdout MAEs, and forecast horizon. The one-step holdout is model selection, not an independent multi-step test or uncertainty interval. Forecast is a conditional projection not a guarantee. Recommend checking against plan, adding rolling-origin multi-step validation and considering structural changes. Follow up with anomaly detection for data-quality investigation.
