# Infrastructure design — Analytics Skill Engine

**Status:** Proposed target design; baseline code exists, live deployment unverified | **Version:** 1.0 | **Date:** 2026-12-10  
**Related:** [PRD](PRD.md) · [Testing strategy](TESTING_STRATEGY.md) · [MCP](MCP.md).

## 1. Architecture decision

Use managed GCP infrastructure, Python for deterministic computation and Vertex AI Gemini/ADK for narrative orchestration. Deploy two private Cloud Run services from one immutable image (REST and MCP modes). Keep GCS as the data/skill source. Use no persistent database for the pilot; introduce managed run metadata storage only when audit/replay requirements justify it. Cloud Run services, not functions or one service per skill, are the baseline implementation.

```mermaid
flowchart TD
    U[Internal analyst] --> A[Vertex AI / ADK agent]
    A --> V[Vertex AI Gemini]
    A -->|Google ID token| R[Private Cloud Run REST]
    C[Authorized GCP MCP client] -->|Google ID token| M[Private Cloud Run MCP]
    X[External MCP client - future] -. OAuth .-> G[OAuth gateway - future]
    G -. entitlement check and service ID token .-> M
    R --> E[Shared Python skill runtime]
    M --> E
    E --> D[(Approved GCS data)]
    E --> S[(Trusted GCS skill registry)]
    E --> P[DuckDB Parquet reader / pandas compute]
    P --> I[Structured evidence and lineage]
    I --> R
    I --> M
    R --> L[Cloud Logging / Monitoring]
    M --> L
    A --> L
    B[GitHub CI / Artifact Registry - target] -. image promotion .-> R
    B -. image promotion .-> M
```

Dashed paths are proposed/future; observability and agent hosting require provisioning. Current ADK wrapper calls REST; MCP is a separate client option. Gemini receives structured aggregates, not raw exposure rows. GCP IAM protects endpoints; the current allowlist is not a per-user authorization system.

## 2. Components and deployment state

| Component | Responsibility | Baseline / target |
|---|---|---|
| Cloud Run REST analytics-skill-engine | /healthz, /v1/skills, /v1/run | Docker and deploy.sh present; deploy unverified |
| Cloud Run MCP analytics-skill-mcp | Streamable HTTP /mcp; tool discovery/execution | Adapter present; transport/live auth unverified |
| Shared runtime | Registry, GCS loader, seven Python handlers and interpretation | Implemented; new CI results unverified |
| Vertex AI + ADK | Skill discovery, orchestration, seven-section narrative | Agent adapter present; hosting/model calls unverified |
| GCS data | CSV/Parquet input with generation preconditions | Loader implemented; actual buckets TBD |
| GCS registry | Trusted JSON instructions, five-minute cache | Optional implementation; actual bucket TBD |
| Artifact Registry / Cloud Build | Store/build deployable image | Source deployment script present; immutable promotion proposed |
| Cloud Logging / Monitoring | Request/error/latency/cost signals | Platform basics expected; custom metrics/dashboard proposed |
| Secret Manager | OAuth provider secrets, if required | Future gateway only; no static service account keys |
| Terraform / WIF | Environment provisioning, keyless GitHub deployments | [Manual GitHub Actions release](CI_CD.md) from `main` after CI passes. Terraform provisioning and immutable image promotion remain proposed. |
| Firestore / Cloud Run Jobs | Run status, lineage and long computations | Future; not deployed |

## 3. Environment topology

Use separate GCP projects for dev/staging/prod where organizational policy permits; no shared runtime service accounts or production bucket access from dev. Proposed region us-east4 for compute (matches script examples), subject to source location, model availability, residency and latency. Configure Vertex region independently; no automatic global fallback for regulated data. Use synthetic dev data and approved de-identified staging samples. Production is restricted to authorized callers and approved prefixes.

| Config | Pilot baseline |
|---|---|
| Cloud Run memory / CPU | 2 GiB / 2 vCPU |
| Concurrency / max instances | 1 / 5 per service |
| Request timeout | 300s (agent REST timeout 290s) |
| Minimum instances | Not explicitly configured; target 0 for dev, evaluate warm prod minimum |
| MAX_ROWS / MAX_FILES | 1,000,000 / 100 |
| MAX_BYTES | 134,217,728 stored bytes (128 MiB) |
| ALLOWED_GCS_PREFIXES | Mandatory comma-delimited approved gs:// prefixes ending in / |
| SKILL_REGISTRY_URI | Optional trusted versioned JSON object |
| SERVICE_MODE | rest or mcp |
| GOOGLE_GENAI_USE_VERTEXAI | TRUE in agent runtime |
| GOOGLE_CLOUD_PROJECT / LOCATION / AGENT_MODEL | Operator settings; approved model/location |

These caps are guardrails, not guaranteed safe capacity: compressed Parquet and pandas copies can exceed memory. Reject overly broad requests, benchmark high-cardinality datasets and lower envelope as necessary. Two services have independent instance caps; apply project-wide quotas and budgets.

## 4. Request and data flow

```mermaid
sequenceDiagram
    participant Client as ADK / MCP client
    participant Run as Cloud Run
    participant GCS as Approved GCS
    participant Py as Skill runtime
    Client->>Run: Discover skills
    Run-->>Client: Instructions and contracts
    Client->>Run: Authorized request with path, scope, mappings
    Run->>Run: Validate request and allowlist
    Run->>GCS: List or fetch object metadata
    Run->>GCS: Read generation-pinned files
    GCS-->>Run: CSV or Parquet
    Run->>Py: Scoped canonical frame
    Py->>Py: Execute handlers, reconcile and build evidence
    Py-->>Run: Metrics, statuses and interpretation_context
    Run-->>Client: Aggregate evidence + source lineage
    Client->>Client: Generate narrative with approved model
```

Current prefix scan is recursive, with homogeneous formats and matching column sets; no glob or Hive path reconstruction. Download to ephemeral storage, DuckDB local Parquet read, pandas computation. Source generations establish object-level lineage, not atomic snapshots. Require immutable data prefixes or a manifest upstream. For production add schema/type checks, expanded byte/column limits, source freshness and grain contracts, response size limits and cancellation. Avoid repeated full scans: inspect_dataset currently loads the dataset too. Future approach: metadata-only profile and DuckDB/BigQuery projection/filter pushdown; choose engine by workload. Do not permit arbitrary SQL or remote extensions from users.

## 5. IAM and trust boundaries

| Principal | Proposed least privilege |
|---|---|
| Analytics REST/MCP runtime service accounts | storage.objectViewer on dedicated approved buckets/managed folders; no write/delete, no broad project access |
| Vertex agent identity | aiplatform.user (or narrower approved permissions) on model project; run.invoker on REST only |
| Approved internal MCP caller | run.invoker on MCP only |
| Registry publisher | narrowly scoped object creation/administration on registry, separate from runtime; review before promotion |
| CI build identity | Artifact Registry writer and required build permissions, scoped to build project/repository |
| CI deploy identity | scoped Cloud Run deployment permissions and iam.serviceAccountUser on approved runtime identities |
| Future OAuth gateway | run.invoker on MCP; narrowly scoped access to its own secrets/entitlement store; no direct dataset reader role |
| Human operators | scoped viewer/monitoring or deployment access based on duty |

All internal service calls use audience-bound Google ID tokens, with audience equal to base service URL. Enforce IAM invoker checks; never grant allUsers/allAuthenticatedUsers to data services. Ingress restrictions are a separate control from authentication; choose internal routing or approved ingress based on client topology and test it. GCS IAM plus application allowlist are defense in depth; do not assume an object prefix alone is a security boundary. Do not leak tokens, raw household IDs, conversion IDs, or sensitive paths in logs. Restrict source and model egress according to policy. Use encrypted storage by default and customer-managed keys if required by policy.

External connector path: HTTPS gateway authenticates user via supported OAuth flow, validates issuer/audience/expiry/scopes and resolves dataset/campaign entitlements on every request (including inspect and discovery where relevant), then obtains its own service identity token for downstream private MCP. Enforce tenant isolation at data and service boundaries; prevent confused-deputy access and forwarded identity spoofing. Gateway must authorize before reading data and filter output disclosure; no anonymous data access. External ChatGPT usage requires eligible account/workspace and approval to send aggregates outside GCP; no connector is currently configured.

## 6. Infrastructure as code and CI/CD

Proposed layout (not files implemented by this design):
```text
infra/
  bootstrap/              # Terraform state, WIF pool/provider, deploy identities
  modules/
    cloud-run/
    storage/
    artifact-registry/
    iam/
    observability/
  environments/{dev,staging,prod}/
.github/workflows/
  ci.yml                  # existing tests
  deploy.yml              # proposed build/promote
```

Use separate state per environment in restricted GCS backend with versioning and locking. Bootstrap identities with approved admin workflow. Pin Terraform/provider versions, commit lock file, use remote plans and approved applies. GitHub OIDC/WIF must restrict immutable repository/owner identity, branch and protected deployment environment; no deployment credentials for fork PRs. Use protected main, required reviews, CI checks, secret/dependency/image scanning, SBOM and immutable image digest. Build once, deploy to dev then staging, run tests, promote same digest to prod with approval. Keep registry URI/generation compatible with code release; publish regenerated registry after skill changes. The existing deploy.sh uses source builds and does not implement this promotion.

Provisioning order: enable required APIs (Run, Build, Artifact Registry, Storage, Vertex AI, IAM, Monitoring/Logging; additional gateway services as needed); create identities and buckets; grant scoped access; build image; deploy REST/MCP; configure agent; verify permissions, health and golden fixtures; enable dashboards; promote. Do not create public buckets.

## 7. Observability and cost

Proposed structured event fields: request_id, environment, service revision/image digest, skill name/version, status, duration_ms, rows, files, bytes, campaign scope hash where approved, registry generation, error class. Do not log raw requests, access tokens or identifiers. Capture per-stage latency (listing/download/parse/compute/agent), request count/5xx/429, skipped/invalid status, memory, instance count, cold starts, Vertex tokens/model errors. Cloud Logging/Monitoring first; optional Datadog export after approval.

Proposed alerts: 5xx >1% for 10 minutes with minimum 20 requests; P95 >30s for representative warm pilot workloads; sustained memory >80%; timeout/OOM; unusual denied access; registry load errors; model grounding eval failure. Tune with staging data, document on-call routes and false-positive handling. Monthly budget alerts at 50/80/100% of approved spend; billing alerts are not hard caps. Enforce quotas, max instances and request budgets separately. Estimate monthly cost using measured vCPU-seconds, GiB-seconds, requests, storage/egress, build and model input/output tokens; no dollar estimate without workload and billing assumptions.

## 8. Reliability, recovery and scale

Initial workload synchronous/stateless: retries for transient read errors only with bounded backoff and deadline; do not retry validation/authorization errors or unbounded expensive computations. Client request IDs and idempotency ledger proposed for asynchronous mode. Current source generation preconditions reject mutations during read; no automatic full snapshot retry. Current registry fails closed on invalid bundle after cache refresh; rollback to previous compatible registry and service revision together. Roll back Cloud Run traffic to last known-good digest, verify golden fixture, document incident. Proposed pilot availability 99.5%; RTO 60 min for service configuration rollback, RPO not applicable to stateless calculations (source recovery owned upstream); future durable run store requires explicit RPO/RTO. Test recovery before claiming targets.

Scale trigger: repeated envelope rejects, memory pressure, or P95 misses. First optimize projection, partition pruning and DuckDB aggregation; then BigQuery for large warehouse-native scans or Cloud Run Jobs with durable status/results. No silent approximate reach; clearly label any future approximation and validate error bounds.

## 9. Launch checklist / decisions

- Confirm project, region, bucket ownership, data classification, IAM roles and ingress.
- Deploy privately, run actual GCS/Parquet, MCP and Vertex tests.
- Add authorization and output disclosure controls before external access.
- Baseline cost and load; establish dashboards, alerts, rollback and runbook.
- Confirm registry version and model/provider policy.
- Obtain analytics, platform, QA and security sign-off.

References: [Cloud Run service authentication](https://docs.cloud.google.com/run/docs/authenticating/service-to-service), [GitHub deployment federation](https://docs.cloud.google.com/iam/docs/workload-identity-federation-with-deployment-pipelines), [repository deployment script](../deploy.sh). This document proposes infrastructure; it does not provision resources or deploy a service.
