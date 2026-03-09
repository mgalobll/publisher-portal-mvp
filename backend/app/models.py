from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

Status = Literal[
    "not_started",
    "in_progress",
    "requires_response",
    "blocked",
    "completed",
]
UpdateSource = Literal["publisher", "internal"]
UserRole = Literal["admin", "publisher"]


class UpdateItem(BaseModel):
    id: str
    source: UpdateSource
    author: str
    message: str
    created_at: datetime
    external_id: Optional[str] = None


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
    jira_ticket_url: str
    description: str
    updates: list[UpdateItem] = Field(default_factory=list)


class ComplianceState(BaseModel):
    status: Status
    monday_item_id: str
    monday_item_url: str
    updates: list[UpdateItem] = Field(default_factory=list)
    attachments: list[UploadedFileMeta] = Field(default_factory=list)


class SlackMessage(BaseModel):
    id: str
    author: str
    message: str
    created_at: datetime
    external_id: Optional[str] = None


class PublisherSlack(BaseModel):
    publisher_id: str
    channel_id: str
    channel_name: str
    channel_url: str
    thread: list[SlackMessage] = Field(default_factory=list)


class Campaign(BaseModel):
    id: str
    publisher_id: str
    name: str
    start_date: datetime
    integration: IntegrationState
    compliance: ComplianceState
    checklist: list[ChecklistItem] = Field(default_factory=list)


class PublisherPage(BaseModel):
    id: str
    name: str
    legal_name: str
    dba: str
    jornaya_entity_code: str
    pocs: list[str]
    links: list[str] = Field(default_factory=list)
    info: str = ""


class PortalUser(BaseModel):
    id: str
    email: str
    display_name: str
    role: UserRole
    publisher_id: Optional[str] = None


class StoredUser(BaseModel):
    user: PortalUser
    password: str


class AuthSession(BaseModel):
    token: str
    user: PortalUser
    created_at: datetime


class AuthLoginRequest(BaseModel):
    email: str
    password: str


class AuthResponse(BaseModel):
    token: str
    user: PortalUser


class ChecklistToggleRequest(BaseModel):
    item_id: str
    completed: bool


class CreateMessageRequest(BaseModel):
    message: str
    author: str = "Publisher"


class CreatePublisherRequest(BaseModel):
    id: str
    name: str
    legal_name: str
    dba: str
    jornaya_entity_code: str
    pocs: list[str]
    links: list[str] = Field(default_factory=list)
    info: str = ""
    slack_channel_id: str
    slack_channel_name: str
    slack_channel_url: str


class CreateCampaignRequest(BaseModel):
    id: str
    name: str
    start_date: datetime
    jira_ticket_key: str
    jira_ticket_url: str
    monday_item_id: str
    monday_item_url: str
    integration_description: str


class CreateUserRequest(BaseModel):
    email: str
    display_name: str
    role: UserRole
    password: str
    publisher_id: Optional[str] = None


class CreateAdminRequest(BaseModel):
    email: str
    display_name: str
    password: str


class SyncStatus(BaseModel):
    provider: Literal["jira", "monday", "slack"]
    status: Literal["configured", "not_configured", "error"]
    details: str


class ExternalSyncSummary(BaseModel):
    statuses: list[SyncStatus]
    last_sync_at: Optional[datetime] = None
