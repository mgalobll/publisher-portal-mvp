from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4

from .models import (
    AuthSession,
    Campaign,
    PortalUser,
    PublisherPage,
    PublisherSlack,
    StoredUser,
    UpdateItem,
    UploadedFileMeta,
)

publisher_pages: dict[str, PublisherPage] = {
    "pub-100": PublisherPage(
        id="pub-100",
        name="Acme Publishing",
        legal_name="Acme Publishing LLC",
        dba="Acme Leads",
        jornaya_entity_code="JEC-93821",
        pocs=["jane@acmepublishing.com", "ops@acmepublishing.com"],
        links=["https://acme-publisher.example"],
        info="Primary auto + home services publisher",
    )
}

publisher_slack_channels: dict[str, PublisherSlack] = {
    "pub-100": PublisherSlack(
        publisher_id="pub-100",
        channel_id="C123456789",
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
}

campaigns: dict[str, Campaign] = {
    "cmp-100": Campaign(
        id="cmp-100",
        publisher_id="pub-100",
        name="Auto - Ping Post - Exclusive",
        start_date=datetime(2026, 2, 10, tzinfo=timezone.utc),
        integration={
            "status": "requires_response",
            "jira_ticket_key": "OPS-4312",
            "jira_ticket_url": "https://jira.example.com/browse/OPS-4312",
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
            "monday_item_url": "https://monday.com/boards/123/pulses/8821",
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
        publisher_id="pub-100",
        name="HVAC - Ping Post Calls - Inbounds",
        start_date=datetime(2026, 2, 25, tzinfo=timezone.utc),
        integration={
            "status": "completed",
            "jira_ticket_key": "OPS-4401",
            "jira_ticket_url": "https://jira.example.com/browse/OPS-4401",
            "description": "Inbound lead delivery and rejection callback are live in staging and production.",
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
            "monday_item_url": "https://monday.com/boards/123/pulses/9010",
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
    "cmp-9189": Campaign(
        id="cmp-9189",
        publisher_id="pub-100",
        name="Jira Sync Test - IN-9189",
        start_date=datetime(2026, 3, 9, tzinfo=timezone.utc),
        integration={
            "status": "not_started",
            "jira_ticket_key": "IN-9189",
            "jira_ticket_url": "https://pxteam.atlassian.net/browse/IN-9189",
            "description": "Sync verification campaign for Jira ticket IN-9189.",
            "updates": [],
        },
        compliance={
            "status": "not_started",
            "monday_item_id": "MON-TEST-9189",
            "monday_item_url": "https://monday.com/boards/test/pulses/9189",
            "updates": [],
            "attachments": [],
        },
        checklist=[
            {"id": "c9189-1", "label": "Confirm Jira sync on IN-9189", "completed": False},
        ],
    ),
}

users: dict[str, StoredUser] = {
    "admin@portal.local": StoredUser(
        user=PortalUser(id="usr-admin-1", email="admin@portal.local", display_name="Portal Admin", role="admin"),
        password="admin123",
    ),
    "publisher@acme.local": StoredUser(
        user=PortalUser(
            id="usr-pub-1",
            email="publisher@acme.local",
            display_name="Acme Publisher",
            role="publisher",
            publisher_id="pub-100",
        ),
        password="publisher123",
    ),
}

sessions: dict[str, AuthSession] = {}

sync_state: dict[str, Optional[datetime]] = {
    "last_sync_at": None,
}


def authenticate_user(email: str, password: str) -> Optional[PortalUser]:
    stored = users.get(email.lower())
    if stored is None or stored.password != password:
        return None
    return stored.user


def create_session(user: PortalUser) -> AuthSession:
    token = str(uuid4())
    session = AuthSession(token=token, user=user, created_at=datetime.now(tz=timezone.utc))
    sessions[token] = session
    return session


def get_session(token: str) -> Optional[AuthSession]:
    return sessions.get(token)


def list_campaigns_for_user(user: PortalUser) -> list[Campaign]:
    values = list(campaigns.values())
    if user.role == "publisher":
        values = [campaign for campaign in values if campaign.publisher_id == user.publisher_id]
    return sorted(values, key=lambda campaign: campaign.start_date, reverse=True)


def get_campaign_for_user(campaign_id: str, user: PortalUser) -> Optional[Campaign]:
    campaign = campaigns.get(campaign_id)
    if campaign is None:
        return None
    if user.role == "publisher" and campaign.publisher_id != user.publisher_id:
        return None
    return campaign


def get_publisher_page_for_user(
    user: PortalUser,
    publisher_id: Optional[str] = None,
) -> Optional[PublisherPage]:
    effective_id = publisher_id
    if user.role == "publisher":
        effective_id = user.publisher_id
    if effective_id is None:
        return None
    return publisher_pages.get(effective_id)


def get_publisher_slack_for_user(
    user: PortalUser,
    publisher_id: Optional[str] = None,
) -> Optional[PublisherSlack]:
    effective_id = publisher_id
    if user.role == "publisher":
        effective_id = user.publisher_id
    if effective_id is None:
        return None
    return publisher_slack_channels.get(effective_id)


def create_admin_user(email: str, display_name: str, password: str) -> PortalUser:
    return create_user(email=email, display_name=display_name, password=password, role="admin", publisher_id=None)


def create_user(
    email: str,
    display_name: str,
    password: str,
    role: str,
    publisher_id: Optional[str],
) -> PortalUser:
    normalized = email.lower()
    if normalized in users:
        raise ValueError("User already exists")
    if role == "publisher" and not publisher_id:
        raise ValueError("Publisher user requires publisher_id")
    if role == "publisher" and publisher_id not in publisher_pages:
        raise ValueError("Publisher not found")

    user = PortalUser(
        id=f"usr-{uuid4()}",
        email=normalized,
        display_name=display_name,
        role=role,
        publisher_id=publisher_id,
    )
    users[normalized] = StoredUser(user=user, password=password)
    return user


def create_publisher_page(
    publisher_id: str,
    name: str,
    legal_name: str,
    dba: str,
    jornaya_entity_code: str,
    pocs: list[str],
    links: list[str],
    info: str,
    slack_channel_id: str,
    slack_channel_name: str,
    slack_channel_url: str,
) -> PublisherPage:
    if publisher_id in publisher_pages:
        raise ValueError("Publisher already exists")

    page = PublisherPage(
        id=publisher_id,
        name=name,
        legal_name=legal_name,
        dba=dba,
        jornaya_entity_code=jornaya_entity_code,
        pocs=pocs,
        links=links,
        info=info,
    )
    publisher_pages[publisher_id] = page
    publisher_slack_channels[publisher_id] = PublisherSlack(
        publisher_id=publisher_id,
        channel_id=slack_channel_id,
        channel_name=slack_channel_name,
        channel_url=slack_channel_url,
        thread=[],
    )
    return page


def update_publisher_page(
    publisher_id: str,
    legal_name: str,
    dba: str,
    jornaya_entity_code: str,
    pocs: list[str],
    links: list[str],
    info: str,
) -> PublisherPage:
    page = publisher_pages[publisher_id]
    page.legal_name = legal_name
    page.dba = dba
    page.jornaya_entity_code = jornaya_entity_code
    page.pocs = pocs
    page.links = links
    page.info = info
    return page


def create_campaign(
    campaign_id: str,
    publisher_id: str,
    name: str,
    start_date: datetime,
    jira_ticket_key: str,
    jira_ticket_url: str,
    monday_item_id: str,
    monday_item_url: str,
    integration_description: str,
) -> Campaign:
    if campaign_id in campaigns:
        raise ValueError("Campaign already exists")
    if publisher_id not in publisher_pages:
        raise ValueError("Publisher not found")

    campaign = Campaign(
        id=campaign_id,
        publisher_id=publisher_id,
        name=name,
        start_date=start_date,
        integration={
            "status": "not_started",
            "jira_ticket_key": jira_ticket_key,
            "jira_ticket_url": jira_ticket_url,
            "description": integration_description,
            "updates": [],
        },
        compliance={
            "status": "not_started",
            "monday_item_id": monday_item_id,
            "monday_item_url": monday_item_url,
            "updates": [],
            "attachments": [],
        },
        checklist=[],
    )
    campaigns[campaign_id] = campaign
    return campaign


def _new_update(
    source: str,
    author: str,
    message: str,
    external_id: Optional[str] = None,
    created_at: Optional[datetime] = None,
) -> UpdateItem:
    return UpdateItem(
        id=str(uuid4()),
        source=source,
        author=author,
        message=message,
        created_at=created_at or datetime.now(tz=timezone.utc),
        external_id=external_id,
    )


def add_integration_update(
    campaign_id: str,
    source: str,
    author: str,
    message: str,
    external_id: Optional[str] = None,
    created_at: Optional[datetime] = None,
) -> UpdateItem:
    campaign = campaigns[campaign_id]
    if external_id and any(item.external_id == external_id for item in campaign.integration.updates):
        return next(item for item in campaign.integration.updates if item.external_id == external_id)

    update = _new_update(
        source=source,
        author=author,
        message=message,
        external_id=external_id,
        created_at=created_at,
    )
    campaign.integration.updates.insert(0, update)
    if campaign.integration.status == "not_started":
        campaign.integration.status = "in_progress"
    if source == "publisher":
        campaign.integration.status = "in_progress"
    return update


def add_compliance_update(
    campaign_id: str,
    source: str,
    author: str,
    message: str,
    external_id: Optional[str] = None,
    created_at: Optional[datetime] = None,
) -> UpdateItem:
    campaign = campaigns[campaign_id]
    if external_id and any(item.external_id == external_id for item in campaign.compliance.updates):
        return next(item for item in campaign.compliance.updates if item.external_id == external_id)

    update = _new_update(
        source=source,
        author=author,
        message=message,
        external_id=external_id,
        created_at=created_at,
    )
    campaign.compliance.updates.insert(0, update)
    if campaign.compliance.status == "not_started":
        campaign.compliance.status = "in_progress"
    if source == "publisher":
        campaign.compliance.status = "in_progress"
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


def add_publisher_slack_message(
    publisher_id: str,
    author: str,
    message: str,
    external_id: Optional[str] = None,
    created_at: Optional[datetime] = None,
) -> None:
    thread = publisher_slack_channels[publisher_id].thread
    if external_id and any(item.external_id == external_id for item in thread):
        return

    thread.insert(
        0,
        {
            "id": str(uuid4()),
            "author": author,
            "message": message,
            "created_at": created_at or datetime.now(tz=timezone.utc),
            "external_id": external_id,
        },
    )


def mark_sync_completed() -> None:
    sync_state["last_sync_at"] = datetime.now(tz=timezone.utc)


def get_last_sync_at() -> Optional[datetime]:
    return sync_state["last_sync_at"]
