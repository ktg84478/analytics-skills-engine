#!/bin/sh
set -eu
case "${SERVICE_MODE:-rest}" in
  rest) exec uvicorn engine.service:app --host 0.0.0.0 --port "${PORT:-8080}" ;;
  mcp) exec python -m engine.mcp_server ;;
  *) echo 'SERVICE_MODE must be rest or mcp' >&2; exit 1 ;;
esac
