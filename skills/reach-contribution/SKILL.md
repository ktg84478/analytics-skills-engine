---
name: reach-contribution
description: Allocate observed deduplicated household reach across delivered media channels using exact Shapley values.
---

# Reach contribution

## When to use
Use delivered exposure data with a consistent HHID identity and channel dimension. For household h reached by k distinct channels, allocate 1/k to each of those channels. Summing across households is the exact Shapley value of the union-of-households game, with no permutation sampling. Deduplicate household/channel pairs before allocation. Exclusive reach is the count of households reached by that channel alone; shared reach counts households also reached elsewhere.

## Execution
Call execute_skill (MCP) or run_analytics (ADK) with skill="reach-contribution". Required canonical columns: hhid, channel. Use one campaign and flight or explicitly state combined scope. Auto mode also runs this skill. Blank and null identifiers or channels are excluded and counted. HHIDs must be stable across channels; never expose raw IDs.

Optional parameters: rows_are_impressions (default false; true only when each row is one delivered impression and event duplicates have been removed upstream), include_spend (default false; true only when spend is additive, nonnegative, single-currency, and mapped to the canonical spend column). Frequency then counts only valid household/channel rows; spend efficiency uses full scoped channel spend, including spend with unknown HHID. Undefined ratios return null. Do not infer either option merely from column presence.

## Interpretation
Report Shapley reach, share of deduplicated reach, exclusive/shared reach, audience redundancy, multichannel distribution, and optional observed frequency or cost efficiency. Shapley credits can be fractional; shares are fractions. Total allocated reach must reconcile to the household union. Do not label these numbers causal lift, predicted reach, or marginal returns on future budget. See the reach skill for directional pairwise incremental reach and Jaccard. Frequency indicates exposure concentration, not a proven saturation threshold.
