---
name: geo-incrementality
description: Plan and measure randomized matched-pair geo spend-increase experiments with business-as-usual control markets; estimate marginal incremental outcomes, iROAS or iCPA.
---

# Geo incrementality

Use explicit skill selection, never infer assignment or eligibility from delivered impressions. No zero-ad holdout is required. The control continues ordinary spend; treatment receives additional budget. This estimates the marginal effect of the tested increase, not the impact of all media.

## Execution
Call run_analytics (or execute_skill over MCP) with skill="geo-incrementality", an authorized GCS path, canonical column mappings, and nested parameters. Require one row per geo/day, a complete date grid, common currency, independent total advertiser outcomes (not platform-attributed conversions), and >=10 matched pairs. Set geo_day_grain_confirmed only after verifying. Use a dedicated experiment dataset; do not filter advertiser outcomes to exposed users or campaign-attributed transactions.

Plan: provide historical daily spend/outcome, geo_group and geo_block both "unassigned"; set mode=plan, duration, increase fraction and seed. Output proposed paired allocation, budget and historical placebo precision diagnostic; do not rerandomize to favor results. Record the assignment, dates, parameters, source generation and approvals before activation. Do not claim calibrated power from placebo noise alone.

Measure: use frozen assignment and blocks on every day; supply pretest_start, pretest_days, test_days and cooldown_days. Confirm randomization, independent outcomes and activation validation from documented evidence; never set confirmations on the user's behalf without evidence. Report any compliance failure; do not substitute ordinary historical differences for a randomized experiment. Baseline spend and outcome must be positive.

## Analytical storytelling
Use seven sections: executive summary, key findings, business implications, recommendations, supporting evidence, limitations and follow-up analysis. Cite exact metric paths, design and windows. Explain modeled spend and outcome counterfactuals, paired bootstrap interval and assignment randomization test as distinct measures. Do not conflate the test of assignment with significance of the spend slope. If the slope interval crosses zero, report inconclusive and suppress actionable iCPA. Report negative lift, do not truncate it. Recommend scaling only after design, compliance, interference and uncertainty review. Never expose household or customer IDs. Geo codes in a planning manifest are allowed; do not expose raw source rows. No autonomous changes to campaigns.

References: docs/geo-incrementality/METHODOLOGY.md, ACTIVATION_STRATEGY.md, PRD.md.
