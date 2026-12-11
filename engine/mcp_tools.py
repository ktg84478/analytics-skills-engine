"""Transport-independent MCP tool implementations; no arbitrary code execution."""
from typing import Any
from fastapi import HTTPException
from . import service
from .models import RunRequest
from .source import SourceError, load_gcs


def discover_skills() -> dict:
    """List the registered analytics skills and their input contracts."""
    return {"skills": service.skills()}


def get_skill(name: str) -> dict:
    """Retrieve a registered skill's instructions and parameter contract."""
    try:
        return service.skill(name)
    except HTTPException as exc:
        raise ValueError(str(exc.detail)) from None


def inspect_dataset(gcs_path: str) -> dict:
    """Inspect columns, inferred types and source lineage; never return raw rows."""
    try:
        frame, provenance = load_gcs(gcs_path)
    except SourceError as exc:
        raise ValueError(str(exc)) from None
    except Exception:
        raise RuntimeError("Could not read source; verify IAM, format and availability.") from None
    return {"gcs_path": gcs_path, "source": provenance,
            "columns": [{"name": str(col), "dtype": str(frame[col].dtype),
                         "null_count": int(frame[col].isna().sum())} for col in frame.columns]}


def execute_skill(gcs_path: str, skill: str = "auto", campaign_id: str | None = None,
                  columns: dict[str, str] | None = None,
                  parameters: dict[str, dict[str, Any]] | None = None) -> dict:
    """Execute registered analytics on an approved GCS path. Use canonical-to-source column mappings and parameters nested by skill name."""
    request = RunRequest(gcs_path=gcs_path, skill=skill, campaign_id=campaign_id,
                         columns=columns or {}, parameters=parameters or {})
    try:
        return service.run(request)
    except HTTPException as exc:
        raise ValueError(str(exc.detail)) from None


def analyze_dataset(gcs_path: str, campaign_id: str | None = None,
                    columns: dict[str, str] | None = None,
                    parameters: dict[str, dict[str, Any]] | None = None) -> dict:
    """Run all schema-eligible baseline skills; report missing inputs and invalid parameters."""
    return execute_skill(gcs_path, "auto", campaign_id, columns, parameters)
