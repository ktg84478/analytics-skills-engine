# PRD: Geo Incrementality / Marginal Media Effectiveness

Status: research MVP; no production or causal reporting approval implied.

## Problem and objective
Attribution describes credited outcomes, not outcomes caused by media. Advertisers often cannot turn off media in a holdout. Measure the incremental return of increased spend while maintaining baseline delivery everywhere using a randomized matched-pair geo design. Users: GTM planners, campaign activation, measurement analysts, advertiser stakeholders. Decision: whether to scale additional budget at the tested margin.

## MVP scope
- Explicit plan and measure modes through the existing GCS / REST / MCP / Vertex adapter. No new service or infrastructure.
- Complete geo-day input contract, fixed matched pair allocation, reproducible seed and proposed incremental budgets.
- Historical placebo precision diagnostic and scenario comparisons by separate calls; no calibrated power promise.
- Two-stage WLS, matched-pair bootstrap, independent assignment randomization diagnostic, signed incremental outcome, lift, iROAS/iCPA and limitations.
- Evidence-based agent narrative; missing/invalid data fails closed. Human confirmation of experiment provenance and activation compliance.
- Documentation, synthetic examples and automated tests.

Non-goals: retrospective causal lift from delivery-only data, no-ad absolute effectiveness, automated DSP writes, unrestricted geography optimization, PII exports, general MMM, guaranteed power or extrapolated ROI.

## Functional requirements and acceptance criteria
| ID | Requirement | Acceptance |
|---|---|---|
| GEO-01 | Discover skill | Registry, REST and MCP return name and exact contract; old archived incrementality remains inactive. |
| GEO-02 | Explicit execution | Auto mode skips geo experiment; no confirmations are inferred. |
| GEO-03 | Validate panel | Reject duplicates, missing days, negative/nonfinite values, zero baselines, changing assignment, invalid periods or fewer than 10 pairs. |
| GEO-04 | Design | Same seed and same history produce same paired assignments; exactly one treatment per pair; budget sum reconciles; insufficient placebo history returns null. |
| GEO-05 | Measure | Require independent outcome, documented randomization, and activation validation; control-only spend regression, treatment delta, outcome WLS recover known synthetic slope. |
| GEO-06 | Uncertainty | Seeded bootstrap refits both stages; report valid draws, 95% interval, and assignment p-value; reject unstable fits or no positive net spend. iCPA null when uncertain or nonpositive. |
| GEO-07 | Interpretation | Evidence paths resolve; narrative distinguishes policy effect and spend slope, model-based and observed totals, marginal and absolute lift. |
| GEO-08 | Delivery controls | Human owns freeze, trafficking, leakage checks, pacing, cooldown and approvals. No autonomous activation. |
| GEO-09 | Registry rollout | Regenerate versioned remote registry, deploy existing service and MCP from reviewed commit, verify health/discovery and integration tests. |

## Input/output
Input: authorized single-experiment CSV or Parquet path, canonical date, geo_id, geo_group, geo_block, spend, geo_outcome; explicit parameters in skill YAML. Planning group/block values are unassigned; measurement values are immutable control/treatment and pair ID. Dates UTC daily; convert business-local dates upstream. Outcome and spend use consistent units. Avoid campaign filters on advertiser-wide outcome data. Output: planning assignment + proposed budget + placebo diagnostic; measurement aggregates + signed effect + intervals + assignment test + caveats; evidence pack. Manifest is stored by caller in approved versioned GCS (not written by this MVP). No raw individual records.

## Success criteria and release
Engineering: deterministic synthetic recovery, invalid input rejection, REST/MCP discoverability, old tests pass. Measurement: independent simulation of null false-positive rate and interval coverage over realistic geo heterogeneity and lag, power calibration for candidate scenarios, A/A placebo and independent replication. Operational: one approved pilot with isolation and full outcome coverage, documented compliance and readout accepted by measurement owner. Track time to design/readout, experiment completion and invalid/inconclusive share; no invented targets.

## Delivery sequence
1. Research MVP implementation and code review.
2. Statistical calibration and independent validation (before client use).
3. Manual DSP pilot and approved GCS data contract.
4. Reporting UX and audit manifest persistence only after pilot; later automated design/power and activation integrations if justified.

## Open decisions
Business KPI and minimum effect; geo granularity and spillover limits; budget threshold; outcome provider and conversion lag; compliance tolerances; approval authority and retention; calibrated inference method for small or dependent markets. Defaults are proposed, not commitments.
