from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from .models import Campaign, PublisherProfile, PublisherSlack, UpdateItem, UploadedFileMeta

publisher_profile = PublisherProfile(
    legal_name="Acme Publishing LLC",
    dba="Acme Leads",
    jornaya_entity_code="JEC-93821",
    pocs=[
        "jane@acmepublishing.com",
        "ops@acmepublishing.com",
    ],
)

publisher_slack = PublisherSlack(
    channel_name="#acme-publisher-onboarding",
    channel_url="https://slack.com/",
    thread=[
        {
            "id": "ps1",
            "author": "Account Manager",
            "message": "Welcome to the shared publisher Slack channel.",
            "created_at": datetime(2026, 3, 1, 11, 0, tzinfo=timezone.utc),
        }
    ],
)

campaigns: dict[str, Campaign] = {
    "cmp-100": Campaign(
        id="cmp-100",
        name="Auto - Ping Post - Exclusive",
        start_date=datetime(2026, 2, 10, tzinfo=timezone.utc),
        integration={
            "status": "requires_response",
            "jira_ticket_key": "OPS-4312",
            "description": (
                "Implement lead post endpoint and S2S postback callback. "
                "Please confirm accepted fields, auth header requirements, and retry behavior."
            ),
            "updates": [
                {
                    "id": "u1",
                    "source": "internal",
                    "author": "Account Manager",
                    "message": "Initial endpoint review completed; waiting on test payload samples.",
                    "created_at": datetime(2026, 3, 2, 14, 30, tzinfo=timezone.utc),
                }
            ],
        },
        compliance={
            "status": "in_progress",
            "monday_item_id": "MON-8821",
            "updates": [
                {
                    "id": "u2",
                    "source": "internal",
                    "author": "Compliance",
                    "message": "Please upload latest consent language document.",
                    "created_at": datetime(2026, 3, 3, 9, 15, tzinfo=timezone.utc),
                }
            ],
            "attachments": [
                {
                    "id": "f1",
                    "filename": "consent-language-v2.pdf",
                    "size_bytes": 240992,
                    "uploaded_at": datetime(2026, 3, 3, 9, 22, tzinfo=timezone.utc),
                }
            ],
        },
        checklist=[
            {"id": "c1", "label": "Submit API endpoint details", "completed": True},
            {"id": "c2", "label": "Confirm pixel implementation", "completed": False},
            {"id": "c3", "label": "Compliance questionnaire", "completed": False},
        ],
    ),
    "cmp-101": Campaign(
        id="cmp-101",
        name="HVAC - Ping Post Calls - Inbounds",
        start_date=datetime(2026, 2, 25, tzinfo=timezone.utc),
        integration={
            "status": "completed",
            "jira_ticket_key": "OPS-4401",
            "description": (
                "Inbound lead delivery and rejection callback are live in staging and production."
            ),
            "updates": [
                {
                    "id": "u3",
                    "source": "internal",
                    "author": "Integrations Engineer",
                    "message": "All postbacks validated in staging.",
                    "created_at": datetime(2026, 3, 1, 17, 5, tzinfo=timezone.utc),
                }
            ],
        },
        compliance={
            "status": "requires_response",
            "monday_item_id": "MON-9010",
            "updates": [
                {
                    "id": "u4",
                    "source": "internal",
                    "author": "Compliance",
                    "message": "Need final confirmation for TCPA language on landing pages.",
                    "created_at": datetime(2026, 3, 4, 16, 45, tzinfo=timezone.utc),
                }
            ],
            "attachments": [],
        },
        checklist=[
            {"id": "c4", "label": "Contract signed", "completed": True},
            {"id": "c5", "label": "Integrations handoff", "completed": True},
            {"id": "c6", "label": "Compliance final approval", "completed": False},
        ],
    ),
    "cmp-102": Campaign(
        id="cmp-102",
        name="Home Security - Branded (ADT) - Email",
        start_date=datetime(2026, 2, 15, tzinfo=timezone.utc),
        integration={
            "status": "in_progress",
            "jira_ticket_key": "OPS-4459",
            "description": "Email lead feed setup and suppression list enforcement for branded offers.",
            "updates": [
                {
                    "id": "u5",
                    "source": "internal",
                    "author": "Integrations Engineer",
                    "message": "Waiting on sample payload for recipient field mapping.",
                    "created_at": datetime(2026, 3, 4, 13, 20, tzinfo=timezone.utc),
                }
            ],
        },
        compliance={
            "status": "not_started",
            "monday_item_id": "MON-9150",
            "updates": [],
            "attachments": [],
        },
        checklist=[
            {"id": "c7", "label": "Confirm SPF/DKIM configuration", "completed": False},
            {"id": "c8", "label": "Share suppression file process", "completed": False},
            {"id": "c9", "label": "Compliance review kickoff", "completed": False},
        ],
    ),
}


def _new_update(source: str, author: str, message: str) -> UpdateItem:
    return UpdateItem(
        id=str(uuid4()),
        source=source,
        author=author,
        message=message,
        created_at=datetime.now(tz=timezone.utc),
    )


def add_integration_update(campaign_id: str, source: str, author: str, message: str) -> UpdateItem:
    update = _new_update(source=source, author=author, message=message)
    campaigns[campaign_id].integration.updates.insert(0, update)
    if campaigns[campaign_id].integration.status == "not_started":
        campaigns[campaign_id].integration.status = "in_progress"
    if source == "publisher":
        campaigns[campaign_id].integration.status = "in_progress"
    return update


def add_compliance_update(campaign_id: str, source: str, author: str, message: str) -> UpdateItem:
    update = _new_update(source=source, author=author, message=message)
    campaigns[campaign_id].compliance.updates.insert(0, update)
    if campaigns[campaign_id].compliance.status == "not_started":
        campaigns[campaign_id].compliance.status = "in_progress"
    if source == "publisher":
        campaigns[campaign_id].compliance.status = "in_progress"
    return update


def add_compliance_attachment(campaign_id: str, filename: str, size_bytes: int) -> UploadedFileMeta:
    uploaded = UploadedFileMeta(
        id=str(uuid4()),
        filename=filename,
        size_bytes=size_bytes,
        uploaded_at=datetime.now(tz=timezone.utc),
    )
    campaigns[campaign_id].compliance.attachments.insert(0, uploaded)
    if campaigns[campaign_id].compliance.status == "not_started":
        campaigns[campaign_id].compliance.status = "in_progress"
    return uploaded


def add_publisher_slack_message(author: str, message: str) -> None:
    publisher_slack.thread.insert(
        0,
        {
            "id": str(uuid4()),
            "author": author,
            "message": message,
            "created_at": datetime.now(tz=timezone.utc),
        },
    )
