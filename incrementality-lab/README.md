# Incrementality Lab

A standalone React walkthrough for a CTV product conversation. All counts, economics and budget rules are synthetic. No client data, platform integrations, real auctions or media buying. Independent of the FastAPI runtime.

Run with Node 20+ from this folder.

```sh
npm install
npm test
npm run build
```

Open Incrementality.html in a browser. The generated file runs offline. No credentials, server or configuration required. Edit model.mjs for fixtures and decision rules. Switching tabs restores each study's defaults.

## Three-minute walkthrough

Open with “If you gave me another dollar of CTV budget, what would have to be true for us to spend it?”

1. **PSA · 60 seconds.** Open View methodology. Randomize before bidding. Follow every assigned household for 14 days. The PSA controls for a won ad slot assuming equivalent delivery and neutral creative. Of 5,000 buyers, control implies 4,000 would have bought anyway. At $240 per order, 1,000 incremental buyers yield $240,000 in sales, $108,000 at 45% contribution margin and $48,000 after media. Open the decision brief. We’re proposing a $12,000 test. At 80% retained efficiency it adds $5,280 in modeled contribution. Lower retained ROAS to 50%. The next dollar returns $2 of revenue and only $0.90 of margin. Hold despite a successful study.
2. **Ghost ads · 40 seconds.** Control households are suppressed. A shadow auction would capture opportunities the advertiser would have won. Assignment remains the analysis unit to avoid selecting on delivery. Only 140 estimated incremental buyers out of 4,600 treated buyers. Lift is uncertain, yet even the upper interval misses the profitability threshold. Redirect the next test toward prospecting.
3. **Geo lift · 40 seconds.** When household matching is incomplete, randomize within matched store markets and count aggregate orders. The eight pairs imply 1,500 incremental orders. Risk $5,625 on another randomized wave. Ask whether the next markets have comparable inventory and enough power.
4. **Difference-in-differences · 40 seconds.** This estimator can also be used within geo studies. The launch region gained 1,300 orders while the comparison region gained 800. The remaining 500 are credible only under parallel untreated trends and no differential shocks. With one region per group, keep the $14,250 contribution estimate directional. Ask for replicated markets.

Close with “Which of these decisions would your advertisers trust enough to change their next media plan?”

## Guardrails

Intervals reflect sampling variation only. Household arms use independent Bernoulli outcomes and a large-sample unpooled rate difference. Geo uses a paired t approximation with seven degrees of freedom. Both assume independent units and comparable measurement. Before launch, specify the primary outcome, power, minimum detectable effect and stopping rules. Audit assignment, contamination, attribution windows and differential match rates. For geo, backtest historical placebo periods and check spillover.

The illustrative rule releases a share of point-estimate contribution only if its lower 95% bound is positive and assumed marginal return clears break-even. This is a planning ceiling. A follow-up power calculation may require a different budget. No fitted response curve or causal forecast. Economics sliders reprice fixed observations. They do not simulate delivery. Reallocate releases zero additional dollars to the current tactic.
