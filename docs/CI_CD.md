# CI/CD and Cloud Run setup

GitHub Actions runs the Python suite on pushes and pull requests. **Deploy to Cloud Run** is a manual release workflow for `main`. It reruns the same suite at the selected commit, then uses `deploy.sh` to deploy REST, MCP, or both to the selected GitHub environment. Cloud Run builds the tracked source from that commit. When deploying both services, each has its own source build and deployment. If the second service fails, the first can already have a new revision.

## Configure each GitHub environment

Create a GitHub environment under **Settings → Environments** for each deployment target. Restrict deployment branches to `main` and configure any required reviewers for the target. Configure the following in that environment.

| Name | Type | Value |
| --- | --- | --- |
| `GCP_PROJECT_ID` | Variable | Google Cloud project ID for the target. |
| `GCP_REGION` | Variable | Cloud Run region. |
| `GCP_WORKLOAD_IDENTITY_PROVIDER` | Variable | Full provider resource name, using the project number. |
| `GCP_DEPLOY_SERVICE_ACCOUNT` | Variable | Email of the service account impersonated by GitHub Actions. |
| `CLOUD_RUN_RUNTIME_SERVICE_ACCOUNT` | Variable | Email of the service account that runs the Cloud Run service. |
| `ALLOWED_GCS_PREFIXES` | Secret | Allowed `gs://` path prefixes ending in `/`, separated by commas. |
| `SKILL_REGISTRY_URI` | Optional secret | Compatible versioned skill registry in GCS. |

In Google Cloud, configure [Workload Identity Federation for GitHub Actions](https://cloud.google.com/iam/docs/workload-identity-federation-with-deployment-pipelines). Restrict federation to the GitHub repository and owner IDs, `refs/heads/main`, and the selected GitHub environment. Allow the matching principal to impersonate the deployment service account. Grant the deployer permission to [deploy from source](https://cloud.google.com/run/docs/deploying-source-code) and act as the runtime account. The deploy script uses `--no-allow-unauthenticated`, so grant `run.services.getIamPolicy` and `run.services.setIamPolicy` for the target services. For existing services, verify the Cloud Run invoker IAM check is enabled and check for public principals in the effective IAM policy. Configure the Google Cloud build identity and enable the required APIs for source deployment. Give the runtime account read access to the allowed GCS data and any configured registry. Cloud Run callers need the invoker role.

## Release a commit

Open **Actions → Deploy to Cloud Run → Run workflow**. Select `main`, the configured GitHub environment, and `rest`, `mcp`, or `both`. REST updates `analytics-skill-engine` and MCP updates `analytics-skill-mcp`. Check the run for test results and the Cloud Run revision reported by each deployment. Verify the deployed service with an authorized caller using the [REST](../README.md#quick-start) or [MCP](MCP.md) instructions.
