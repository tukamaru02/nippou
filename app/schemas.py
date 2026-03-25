from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ReportFields(BaseModel):
    site_name: str | None = Field(default=None)
    work_date: str | None = Field(default=None)
    weather: str | None = Field(default=None)
    members_count: int | None = Field(default=None)
    start_time: str | None = Field(default=None)
    end_time: str | None = Field(default=None)
    work_summary: str = Field(default="")
    work_details: list[str] = Field(default_factory=list)
    issues: list[str] = Field(default_factory=list)
    safety_notes: list[str] = Field(default_factory=list)
    next_actions: list[str] = Field(default_factory=list)
    remarks: list[str] = Field(default_factory=list)


class WorkflowDebug(BaseModel):
    transcript: str
    extracted_fields: ReportFields


class ReportRecord(BaseModel):
    id: str
    created_at: datetime
    status: Literal["completed"] = "completed"
    audio_filename: str
    transcript: str
    structured: ReportFields
    formatted_report: str
    workflow: WorkflowDebug


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    mock_ai: bool


class ErrorResponse(BaseModel):
    detail: str


class TranscriptCreateRequest(BaseModel):
    transcript: str = Field(min_length=1)
