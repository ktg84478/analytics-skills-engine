#!/usr/bin/env bash
set -euo pipefail
: "${PROJECT_ID:?set PROJECT_ID}" "${REGION:?set REGION}" "${SERVICE_ACCOUNT:?set SERVICE_ACCOUNT}" "${ALLOWED_GCS_PREFIXES:?set ALLOWED_GCS_PREFIXES}"
SERVICE_MODE="${SERVICE_MODE:-rest}"
case "$SERVICE_MODE" in
  rest) SERVICE_NAME="analytics-skill-engine" ;;
  mcp) SERVICE_NAME="analytics-skill-mcp" ;;
  *) echo "SERVICE_MODE must be rest or mcp" >&2; exit 1 ;;
esac
REGISTRY_ENV=""
if [[ -n "${SKILL_REGISTRY_URI:-}" ]]; then REGISTRY_ENV="|SKILL_REGISTRY_URI=${SKILL_REGISTRY_URI}"; fi
gcloud run deploy "$SERVICE_NAME" --source . --project "$PROJECT_ID" --region "$REGION" \
  --service-account "$SERVICE_ACCOUNT" --no-allow-unauthenticated \
  --memory 2Gi --cpu 2 --concurrency 1 --timeout 300 --max-instances 5 \
  --set-env-vars "^|^SERVICE_MODE=${SERVICE_MODE}|ALLOWED_GCS_PREFIXES=${ALLOWED_GCS_PREFIXES}|MAX_BYTES=134217728|MAX_FILES=100|MAX_ROWS=1000000${REGISTRY_ENV}"
