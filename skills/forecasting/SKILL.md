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
