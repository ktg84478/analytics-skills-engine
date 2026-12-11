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

## Analytical storytelling

Use seven sections: executive summary, key findings, business implications, recommendations, supporting evidence, limitations, and follow-up analysis. Reference exact returned metrics and their scope; never invent missing inputs or treat skipped results as zero. Report deduplicated reach, exclusive reach and directional incremental reach with the baseline and comparison named. Explain that incremental reach is observed additional households versus the selected baseline, not causal lift. Jaccard is intersection/union, not the fraction of either channel reached. Investigate high overlap only relative to campaign objectives; overlap may be intentional. Follow up with reach-contribution for order-independent allocation and frequency/cost where confirmed.
