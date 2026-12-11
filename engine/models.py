from pydantic import BaseModel, ConfigDict, Field
from typing import Any

class RunRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    gcs_path: str = Field(min_length=6, max_length=2048)
    skill: str = Field(default='auto', max_length=64)
    campaign_id: str | int | None = None
    columns: dict[str, str] = Field(default_factory=dict)
    parameters: dict[str, dict[str, Any]] = Field(default_factory=dict)
