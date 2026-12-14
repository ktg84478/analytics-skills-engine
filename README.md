# Analytics Skill Engine

A deployable Python/FastAPI Cloud Run service, seven analytics skills, a GCS-backed data loader, optional versioned remote skill registry, and an agent adapter. This is a bounded research/analytics starter, not a production multi-tenant platform.

## Product and engineering documentation

- [Product requirements (PRD)](docs/PRD.md): user journeys, requirements, skill acceptance criteria and release gates.
- [Infrastructure design](docs/INFRASTRUCTURE_DESIGN.md): GCP topology, IAM, deployment, observability, cost and scaling.
- [Testing strategy](docs/TESTING_STRATEGY.md): mathematical validation, data/API contracts, agent evaluation, security, load and UAT.

These documents distinguish the implemented baseline from proposed production infrastructure and release targets.

## Portable coding skill

[Orchestrator, retrieval and lineage expert](.agents/skills/orchestrator-retrieval-lineage/README.md) is a separate, branch-aware coding skill for existing repositories. It discovers architecture, source-to-consumer lineage, metric contracts and code/data/config promotion before proposing changes. It is not part of the Cloud Run analytics runtime. Copy the skill into the target checkout; keep proprietary context there.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q
export PROJECT_ID=my-project REGION=us-east4
export SERVICE_ACCOUNT=analytics-runtime@$PROJECT_ID.iam.gserviceaccount.com
export BUCKET=my-data-bucket
export ALLOWED_GCS_PREFIXES="gs://$BUCKET/analytics/"
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com storage.googleapis.com --project "$PROJECT_ID"
gcloud iam service-accounts create analytics-runtime --project "$PROJECT_ID"
gcloud storage buckets add-iam-policy-binding "gs://$BUCKET" --member="serviceAccount:$SERVICE_ACCOUNT" --role=roles/storage.objectViewer
gcloud storage cp examples/reach.csv "gs://$BUCKET/analytics/reach.csv"
./deploy.sh
```

The deployer requires Cloud Run deployment/build permissions and permission to act as the runtime account. If the service account already exists, skip its creation. Grant the build identity the necessary source deployment permissions for your organization. The bucket grant above covers the entire bucket; for sensitive data use a dedicated bucket or enforce narrower access with managed folders and appropriate IAM. The application prefix allowlist is an additional restriction, not a replacement for IAM.

For repeatable releases from GitHub Actions, see [CI/CD and Cloud Run setup](docs/CI_CD.md).

```bash
URL=$(gcloud run services describe analytics-skill-engine --project "$PROJECT_ID" --region "$REGION" --format='value(status.url)')
# Grant the caller (user or agent service account) roles/run.invoker on this service.
# Example for an agent service account:
gcloud run services add-iam-policy-binding analytics-skill-engine --project "$PROJECT_ID" --region "$REGION" --member="serviceAccount:AGENT_SA_EMAIL" --role=roles/run.invoker
# Local developer smoke test; the active gcloud user also needs invoker access.
curl -fsS "$URL/v1/run" -H "Authorization: Bearer $(gcloud auth print-identity-token)" -H 'Content-Type: application/json' -d "{\"gcs_path\":\"gs://$BUCKET/analytics/reach.csv\",\"campaign_id\":\"100\",\"skill\":\"auto\"}"
```

Expected: total reach 4; CTV reach 2; OLV reach 3; CTV→OLV incremental reach 2; Shapley reach: CTV 1.5 and OLV 2.5 (total 4); other skills skipped because required columns are absent. API exposes `GET /v1/skills`, `GET /v1/skills/{name}`, `POST /v1/run`, `GET /healthz`, `/openapi.json`.

## Give it a GCS path

The minimum request is `{"gcs_path":"gs://bucket/analytics/file.parquet"}`. `skill` defaults to `auto`. For a folder use a trailing slash. This is a recursive prefix scan, not a glob. CSV or Parquet objects must share the same physical schema; do not mix formats. Hive partition values present only in object paths are not reconstructed. Materialize necessary columns in the data. Canonical mappings are canonical-name → source-name. Example:

```json
{
  "gcs_path": "gs://bucket/analytics/campaign-100/",
  "skill": "reach",
  "campaign_id": "100",
  "columns": {"hhid": "household_id", "channel": "media_channel"},
  "parameters": {"reach": {"baseline_channel": "CTV", "comparison_channel": "OLV"}}
}
```

Return statuses: `ok`, `skipped` (missing columns), `invalid_input` (unusable values/parameters). Inspect each result even when HTTP status is 200. `source` includes object names and generation IDs; `scoped_rows` reflects the campaign filter. If no campaign is specified, the entire dataset is the scope; do not run across incompatible campaigns by accident. All timestamps are normalized to UTC; transform source data first if reporting requires another calendar. Source files should be nonoverlapping at their declared grain. Repeated records are intentionally deduplicated only where specified. Auto mode checks schema eligibility, not business semantics; ensure a dataset's grain is appropriate for each skill before relying on it.

## Baseline skills

| Skill | Required canonical columns | Parameters / method |
|---|---|---|
| reach | hhid, channel | Optional baseline_channel and comparison_channel; exact distinct HHID counts, overlap, incremental and exclusive reach, Jaccard. Supply exposure rows only. |
| pacing | date, spend | budget, start_date, end_date, as_of_date (required). Uniform daily budget, run rate. One currency, additive spend. |
| attribution | conversion_id, channel, touch_timestamp, conversion_timestamp | model (linear or last_touch), lookback_days (30). One row per conversion-touch; include unmatched conversions only via a separate reconciliation source; input coverage does not capture conversions absent from file. |
| forecasting | date, value | horizon_days (14). Seasonal naive vs last value, one-step holdout MAE; contiguous daily totals. |
| geo-incrementality | date, geo_id, geo_group, geo_block, spend, geo_outcome | Explicit plan or measure mode for randomized geo spend increases; independent advertiser outcomes; no unexposed holdout required. |
| reach-contribution | hhid, channel | Exact Shapley reach allocation; shared/exclusive reach and redundancy; opt-in rows_are_impressions and include_spend for frequency and cost efficiency. |
| anomaly-detection | date, value | window_days (28), threshold (3.5). Prior-window median/MAD; zero MAD separately flagged. |

`*_pct_*` reach metrics are fractions, not numbers on a 0–100 scale. Forecasting and anomaly detection share the `value` mapping in one request; execute separately for different measures. Pacing requires a supplied budget and dates rather than guessing them. Delivered exposure data alone cannot establish causal lift. The old incrementality estimator remains archived. The explicit geo-incrementality skill supports randomized paired geographic spend increases with independent advertiser outcomes and documented activation.

## Reach contribution from delivered data

For each household reached across k distinct channels, each channel receives 1/k reach credit. Credits are exact Shapley values for the coverage game, independent of channel ordering, and sum to observed deduplicated reach. No treatment/control or conversion fields are required. See [skill instructions](skills/reach-contribution/SKILL.md). Frequency and spend efficiency are opt-in because row grain and additive spend must be confirmed. They describe observed delivery, not causal impact or future budget ROI.

**Migration:** replace any incrementality calls with reach-contribution only for observed reach analysis; the meanings differ. Redeploy both REST and MCP services. If using a remote registry, regenerate it with `python export_registry.py > registry.json` and publish a new versioned object, then set `SKILL_REGISTRY_URI` to that object. Old registry bundles fail validation because the active skill names changed.

## Optional GCS skill registry

Every skill has `SKILL.md` and `skill.yaml`. The default registry is packaged in the container. To update agent instructions independently of compute, export a JSON bundle and publish it to an operator-controlled, versioned registry bucket:

```bash
python export_registry.py > registry.json
gcloud storage cp registry.json gs://TRUSTED_REGISTRY_BUCKET/skills/v1/registry.json
export SKILL_REGISTRY_URI=gs://TRUSTED_REGISTRY_BUCKET/skills/v1/registry.json
./deploy.sh
```

Grant runtime read access to this object/bucket. The URI is an operator setting, never a request parameter. The registry cache refreshes after five minutes; invalid bundles fail closed. Remote bundles may update only instructions and version labels, not handler names, parameter contracts or required columns. Never grant untrusted users write access: skill instructions are agent control material. To add a new executable skill, implement a registered Python handler, its metadata, and tests; deploy reviewed code. To change instructions at the same URI, publish a new object generation. This avoids arbitrary uploaded Python/SQL execution. The registry version is an instruction version; service code version is independent.

## ADK and other agents

```bash
pip install -r requirements-agent.txt
export ANALYTICS_SERVICE_URL="$URL"
export GOOGLE_GENAI_USE_VERTEXAI=TRUE
export GOOGLE_CLOUD_PROJECT="$PROJECT_ID"
export GOOGLE_CLOUD_LOCATION=us-central1
adk web .
```

`agent/agent.py` exposes `root_agent` and imports two function tools from `agent/tools.py`. For deployed callers the agent identity needs Cloud Run Invoker, and its model identity needs Vertex AI permissions. `fetch_id_token` uses an available workload/service-account identity; ordinary local user ADC alone may not supply an ID token. Use the curl smoke test or approved impersonation for local service access. Do not distribute service account keys. The audience is the base service URL, not the `/v1/run` URL. The private Cloud Run service is not automatically accessible from ChatGPT. To call it inside a future ChatGPT chat, configure an authorized connector/action (for example an MCP gateway using supported OAuth and server-side service identity). This repository includes the callable HTTP API, ADK tool wrapper and private MCP server, not a deployed ChatGPT connector. ADK runtime integration has not been verified in this environment.

## Operations and limitations

- GCS files are downloaded to ephemeral storage with generation preconditions, then CSV is read using pandas and Parquet using DuckDB. Computations currently run in pandas. This is not a distributed or streaming engine; it does not directly scan GCS with DuckDB. Limits: 100 files, 128 MiB stored input, one million rows, 2 GiB Cloud Run memory and one concurrent request per instance. Compressed Parquet may expand beyond memory; use preaggregated marts and narrower prefixes. For large datasets, implement partition pruning, DuckDB SQL pushdown or BigQuery execution.
- Cloud Run IAM protects the endpoints, but does not implement per-user or per-campaign entitlements. Deploy only to authorized internal callers; separate tenants or add application authorization before sharing across tenants. Avoid publishing sensitive HHIDs, conversion IDs, or row-level output.
- No live deployment, live bucket access, container build, Parquet reader execution or ADK model call was possible in the build environment. The tests use synthetic fixtures and mocked GCS downloads. Pin and audit resolved dependencies in CI before production; add live integration tests, monitoring, request budgets, and data quality reconciliation.
- Source coverage and generations are returned for reproducibility; a folder is not a transactional dataset snapshot. Use immutable source prefixes or a manifest for consistent production runs.

## MCP transport

Deploy the same execution engine as a private Streamable HTTP MCP service using `SERVICE_MODE=mcp ./deploy.sh`. See [MCP deployment and ChatGPT integration](docs/MCP.md) for tool discovery, security boundaries and remaining OAuth gateway work.

## Analytical storytelling

Every run returns an additive `interpretation_context` evidence pack with seven narrative sections, evidence paths, derived reach efficiency (when spend is enabled), conditional actions, limitations, skipped skills and cross-skill scope checks. The [storytelling contract](skills/STORYTELLING.md) guides Vertex/ADK and other MCP clients. The agent generates the narrative; the REST/MCP engine itself does not invoke an LLM. Publish a refreshed remote registry if configured so clients receive the latest per-skill instructions.

## Geo budget experiments (research MVP)
See [methodology](docs/geo-incrementality/METHODOLOGY.md), [activation strategy](docs/geo-incrementality/ACTIVATION_STRATEGY.md), [PRD](docs/geo-incrementality/PRD.md), [skill](skills/geo-incrementality/SKILL.md) and [request example](examples/geo_incrementality_request.json). Explicit selection is required; auto skips the skill. Re-export and publish the remote registry before deploying because the executable catalog has changed. Confirm design and outcome provenance manually. Research MVP pending statistical calibration and pilot.
