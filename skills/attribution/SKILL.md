---
name: attribution
description: Apply linear or last-touch credit to eligible observed conversion paths. Deduplicate identical touch rows; tied last touches share credit. Credit must reconcile to attributed conversions. Not causal attribution.
---

# Attribution

## When to use
Apply linear or last-touch credit to eligible observed conversion paths. Deduplicate identical touch rows; tied last touches share credit. Credit must reconcile to attributed conversions. Not causal attribution.

## Execution
Call `run_analytics` with the GCS source path and `skill="attribution"`. Required columns: conversion_id, channel, touch_timestamp, conversion_timestamp. Supply column mappings if source names differ. Use skill-scoped parameters.

## Response
Report computed metrics, source coverage, assumptions and any warnings. If status is not ok, explain why and request the missing data or parameters. Never invent metrics or expose raw identifiers.

## Analytical storytelling

Use seven sections: executive summary, key findings, business implications, recommendations, supporting evidence, limitations, and follow-up analysis. Reference exact returned metrics and their scope; never invent missing inputs or treat skipped results as zero. Report observed input, attributed and unattributed conversions, model and channel credits; reconcile credit to attributed conversions. Credits are model allocations among observed paths, not incremental sales, causal lift or comprehensive conversion coverage. Do not infer ROAS or CPA without matched spend and outcome value. Suggest comparing linear and last-touch under the same window and investigating missing paths.
