# Product requirements — Analytics Skill Engine

**Status:** Proposed baseline / implementation in progress | **Version:** 1.0 | **Date:** 2026-12-10  
**Audience:** Product, analytics, engineering, QA, platform operations and security.  
**Companion documents:** [Infrastructure design](INFRASTRUCTURE_DESIGN.md) · [Testing strategy](TESTING_STRATEGY.md).

## 1. Problem and product vision

Media analysts repeatedly translate business questions into one-off data pulls, mathematics, QA and narratives. Results are difficult to reproduce, and different tools can apply different definitions. Provide a reusable, model-independent skill engine that accepts an authorized GCS dataset and a business question, executes registered deterministic analytical methods, and returns evidence for a decision-oriented narrative. Vertex AI Gemini with ADK is the primary agent runtime; REST and MCP enable reuse by other authorized clients.

**Primary outcome:** From a GCS path to a defensible media insight, without manually writing a new query or script for every request.

## 2. Users and jobs to be done

| Persona | Job | Success |
|---|---|---|
| Media analyst | Investigate observed channel reach and performance | Reconciled metrics, assumptions and source lineage |
| Media planner / GTM | Identify complementary inventory and delivery opportunities | Evidence-backed hypotheses and actionable follow-up |
| Analytics engineer | Publish a repeatable skill | Reviewed handler, YAML, instructions and tests; no new service for each skill |
| Platform operator | Deploy and operate a bounded, secure service | Observable costs, access controls, rollback and reproducibility |

## 3. Scope and priorities

P0 is the internal, trusted-caller pilot; P1 is controlled production expansion. Priority is a proposal, not a delivery-date commitment.

| ID | Priority | Requirement | Current baseline |
|---|---|---|---|
| FR-01 | P0 | Accept authorized gs:// CSV/Parquet object or homogeneous recursive prefix | Implemented; live GCS/Parquet unverified |
| FR-02 | P0 | Discover skill definitions and input contracts through REST and MCP | Implemented |
| FR-03 | P0 | Map canonical fields to source columns and optionally filter campaign ID | Implemented; explicit date/metric/grain confirmation remains client responsibility |
| FR-04 | P0 | Execute a named skill or auto mode; report ok/skipped/invalid_input for each selected skill | Implemented |
| FR-05 | P0 | Return deterministic reach, overlap, Shapley contribution and reconciled evidence | Implemented |
| FR-06 | P0 | Execute pacing, attribution, forecasting and anomaly analysis only with applicable inputs | Implemented; attribution requires conversion paths |
| FR-07 | P0 | Return source object generations, scoped rows, metrics and interpretation_context | Implemented |
| FR-08 | P0 | Agent generates seven-section evidence-grounded narrative | Prompt contract implemented; live agent evaluation pending |
| FR-09 | P0 | Use private IAM-authenticated compute and an operator-controlled skill registry | Configured; live security validation pending |
| FR-10 | P0 | Reject unsupported/malformed/oversized data and fail closed on unauthorized paths | Baseline checks implemented; additional resource and adversarial tests pending |
| FR-11 | P1 | OAuth MCP gateway for eligible external clients; verify user/campaign entitlements | Not implemented |
| FR-12 | P1 | Partition pruning, query pushdown and asynchronous jobs for larger data | Not implemented |
| FR-13 | P1 | Versioned run records, replay, cost attribution and audited access | Not implemented |
| FR-14 | P1 | Governed release workflow and Terraform-managed environments | Not implemented |
| FR-15 | P1 | Explicit dataset manifests and scope metadata (flight, time zone, units, grain, currency, completeness) | Not implemented |

Non-goals: causal conversion lift from delivered data; autonomous budget changes; raw household/identifier exports; arbitrary user-submitted Python or SQL; real-time bidding; guaranteed future media returns; general-purpose BI replacement. The archived estimator stays disabled. Explicit randomized geo spend-increase experiments are scoped in [the geo PRD](geo-incrementality/PRD.md); delivered-only causal lift remains out of scope.

## 4. User journey and interaction contract

1. Analyst supplies GCS path and question (e.g., which channel adds distinct households?).
2. Agent discovers skills and inspects schema if needed. Confirm scope, row grain, metric meaning, dates and currency when consequential. Never guess budget or conversion data.
3. Agent invokes run_analytics (ADK) or execute_skill/analyze_dataset (MCP). Auto checks schema eligibility, not business semantics; incompatible measures should be run separately.
4. Service validates scope and allowlist, loads bounded data, filters campaign, computes applicable metrics and returns evidence. No LLM performs the core calculations.
5. Agent synthesizes executive summary, key findings, implications, recommendations, evidence, limitations and follow-up analysis. Report blockers when no skill succeeds.

Example request:

```json
{
  "gcs_path": "gs://example-bucket/analytics/campaign-100/",
  "skill": "reach-contribution",
  "campaign_id": "100",
  "columns": {"hhid": "household_id", "channel": "media_channel"},
  "parameters": {"reach-contribution": {"rows_are_impressions": false, "include_spend": false}}
}
```

Current response includes gcs_path, campaign_id, source, scoped_rows, results and interpretation_context. A 200 may contain skipped or invalid results; inspect each status. Null means undefined, never zero. Narrative generation is client-side; the API itself returns evidence, not generated prose.

## 5. Skill acceptance criteria

| Skill | Data contract | Acceptance criteria |
|---|---|---|
| reach | hhid, channel; exposure rows | Union deduplicated; exclusive reach correct; directional incremental reach and Jaccard agree with set arithmetic; blank/null rows counted as excluded |
| reach-contribution | hhid, channel; optional additive spend and confirmed impression grain | Each HHID reached across k channels contributes 1/k to each; credits sum to union within tolerance; row-order invariant; frequency only on opt-in; spend efficiency undefined for zero denominator |
| pacing | date, spend; positive budget and start/end/as-of dates | Expected spend is budget × elapsed/flight days; run-rate projection separate from actual; missing days flagged; UTC dates |
| attribution | conversion_id, channel, touch_timestamp, conversion_timestamp | Linear/last-touch credit sums to eligible observed conversions; reject inconsistent timestamps; no causal claims |
| forecasting | date, value; ≥28 contiguous days | Compare 7-day seasonal and last-value baselines on 14-day one-step holdout; no future leakage; disclose absence of calibrated uncertainty |
| anomaly-detection | date, value; history longer than window | Trailing median/MAD excludes current observation; zero-MAD handled separately; flags are not confirmed incidents |

Cross-skill: never add reach and Shapley union totals; check reconciliation; align time windows before comparing pacing spend with reach spend; treat anomalous observations as hypotheses. Reach efficiency index = Shapley share / spend share, calculated only when enabled and total spend is positive, with zero channel spend undefined.

## 6. Proposed nonfunctional requirements

These are release targets, not measured results. Rebaseline following staging load tests.

| ID | Target |
|---|---|
| NFR-01 | 100% golden-fixture metric agreement for integer counts; floats within 1e-8 absolute or 1e-12 relative where applicable |
| NFR-02 | 100% denial of unauthorized callers, GCS prefixes and cross-tenant scenarios applicable to launch scope |
| NFR-03 | P95 REST/MCP computation ≤30s for a warm, 100k-row representative CSV/Parquet fixture; full pilot envelope ≤240s or controlled rejection |
| NFR-04 | 99.5% monthly successful service availability target for valid, in-envelope requests during pilot; measure separately from user input rejections |
| NFR-05 | ≥90% branch coverage of mathematical, authorization and interpretation logic; no skipped required integration checks at release |
| NFR-06 | Every factual narrative claim supported by returned evidence; zero unsupported causal claims or invented numeric metrics in release eval set |
| NFR-07 | No raw HHID/conversion IDs in outputs or logs; no long-lived keys in repository or runtime |
| NFR-08 | Per-run latency, bytes, rows and skill status observable; per-run cost targets established from baseline measurements before production |

## 7. Product success and measurement

Proposed pilot KPIs: median time to first validated insight under 5 minutes for prepared datasets; ≥50% reduction versus manual analysis on a paired benchmark of at least 10 tasks; ≥90% analyst acceptance of relevance/actionability on a reviewed sample; 100% numerical correctness on approved fixtures. Measure tool success excluding valid input rejections separately from analyst task success. Baselines, sample size beyond the initial benchmark, cost thresholds and SLO owners require pilot sign-off.

## 8. Roadmap and release gates

- **Phase 0 — code baseline:** seven active skills, shared interpretation context, REST/MCP, ADK adapter and mocked tests. Existing repository, not a verified deployment.
- **Phase 1 — internal pilot:** dev/staging deployment, GCS/Parquet smoke tests, IAM denial tests, Vertex narrative evaluation and operational dashboards. P0 gates must pass.
- **Phase 2 — controlled scale:** Terraform, immutable release promotion, performance hardening, run lineage and cost budgets.
- **Phase 3 — external clients:** OAuth gateway, entitlement policy, independent security review, connector integration and per-tenant audit. No external rollout before P1 security gates pass.

## 9. Dependencies and decisions

Product/analytics approve metric definitions, dataset grain and narrative quality. Engineering owns handlers, API and agent. Platform owns IAM, cloud provisioning, quotas and CI/CD. QA owns independent fixtures and release evidence. Security approves data movement, model governance and external gateway. These are proposed role assignments, not named staffing commitments.

Open decisions: GCP project/region, identity provider, data residency, allowed dataset owners/prefixes, disclosure thresholds for small cohorts, budget caps, service support hours, and whether external model access to aggregate results is permitted. Public GitHub must contain only synthetic examples and generic configuration.
