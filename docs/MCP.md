# Remote MCP integration

Deploy a private, stateless Streamable HTTP MCP service alongside the REST API. Both use the same bounded GCS ingestion and seven registered Python analytical handlers. Vertex AI / ADK can use the original REST adapter or an authenticated MCP client. The MCP transport itself does not call a model.

```bash
# Set the same PROJECT_ID, REGION, SERVICE_ACCOUNT and ALLOWED_GCS_PREFIXES
# as in README.md. Use a least-privilege runtime identity.
SERVICE_MODE=mcp ./deploy.sh
MCP_URL=$(gcloud run services describe analytics-skill-mcp \
  --project "$PROJECT_ID" --region "$REGION" --format='value(status.url)')
echo "$MCP_URL/mcp"
```

Grant the approved workload caller `roles/run.invoker` on `analytics-skill-mcp`. Use an audience-bound Google ID token for the base service URL in the HTTP Authorization header. No public invocation. Tools: `discover_skills`, `get_skill`, `inspect_dataset`, `execute_skill`, `analyze_dataset`. `inspect_dataset` reads the bounded dataset (not a metadata-only scan) and returns column names, pandas types, null counts and source lineage, not raw rows. All tools inherit the allowlist and resource limits. No arbitrary code or SQL. There is no persistent run store or `validate_results(run_id)` tool yet.

## ChatGPT connection (not yet deployed)

Cloud Run IAM authentication is appropriate for GCP workloads, but is not itself a ChatGPT-compatible OAuth authorization server. Deploy an OAuth-capable HTTPS MCP gateway that authenticates the end user, enforces their dataset/campaign entitlements, and forwards to the private Cloud Run service with a Google ID token from its own service account. Do not make the data service public or share service account keys. The gateway must implement the MCP client-compatible authorization flow, discovery metadata and token validation, including audience/resource and scopes. Enable the custom MCP app in an eligible ChatGPT workspace after the gateway is tested. The gateway is intentionally not implemented here: identity provider, tenant and entitlement policy are deployment-specific.

## Validation

Run `python -m pytest -q`. The transport smoke test requires `pip install -r requirements-mcp.txt` and `pytest`; it checks MCP discovery and a tool invocation with mocked data. No live Cloud Run deployment, OAuth handshake, Vertex call or GCS IAM verification was performed in the authoring environment. Do not consider this production multi-tenant ready.

## Narrative synthesis

Discover the skill instructions before execution. `execute_skill` and `analyze_dataset` include `interpretation_context` in their response. Use its seven-section contract, evidence paths and scope checks plus the returned metrics to synthesize a business narrative in the client. The MCP server does not make a Vertex model call. If no skills succeed, report blockers rather than recommendations.

Geo experiments require explicit execute_skill selection and documented parameters; see [geo PRD](geo-incrementality/PRD.md). Auto skips geo experiments.
