from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Status = Literal[
    "not_started",
    "in_progress",
    "requires_response",
    "blocked",
    "completed",
]
UpdateSource = Literal["publisher", "internal"]


class UpdateItem(BaseModel):
    id: str
    source: UpdateSource
    author: str
    message: str
    created_at: datetime


class ChecklistItem(BaseModel):
    id: str
    label: str
    completed: bool


class UploadedFileMeta(BaseModel):
    id: str
    filename: str
    size_bytes: int
    uploaded_at: datetime


class IntegrationState(BaseModel):
    status: Status
    jira_ticket_key: str
    description: str
    updates: list[UpdateItem] = Field(default_factory=list)


class ComplianceState(BaseModel):
    status: Status
    monday_item_id: str
    updates: list[UpdateItem] = Field(default_factory=list)
    attachments: list[UploadedFileMeta] = Field(default_factory=list)


class SlackMessage(BaseModel):
    id: str
    author: str
    message: str
    created_at: datetime


class PublisherSlack(BaseModel):
    channel_name: str
    channel_url: str
    thread: list[SlackMessage] = Field(default_factory=list)


class Campaign(BaseModel):
    id: str
    name: str
    start_date: datetime
    integration: IntegrationState
    compliance: ComplianceState
    checklist: list[ChecklistItem] = Field(default_factory=list)


class PublisherProfile(BaseModel):
    legal_name: str
    dba: str
    jornaya_entity_code: str
    pocs: list[str]


class ChecklistToggleRequest(BaseModel):
    item_id: str
    completed: bool


class CreateMessageRequest(BaseModel):
    message: str
    author: str = "Publisher"
