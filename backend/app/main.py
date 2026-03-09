from __future__ import annotations

import asyncio
import contextlib
import os
from typing import Optional

from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .data import (
    add_compliance_attachment,
    add_compliance_update,
    add_integration_update,
    add_publisher_slack_message,
    authenticate_user,
    create_admin_user,
    create_campaign,
    create_publisher_page,
    create_session,
    create_user,
    get_campaign_for_user,
    get_publisher_page_for_user,
    get_publisher_slack_for_user,
    get_session,
    list_campaigns_for_user,
    publisher_pages,
    publisher_slack_channels,
    update_publisher_page,
    users,
)
from .models import (
    AuthLoginRequest,
    AuthResponse,
    Campaign,
    ChecklistToggleRequest,
    CreateAdminRequest,
    CreateCampaignRequest,
    CreateMessageRequest,
    CreatePublisherRequest,
    CreateUserRequest,
    ExternalSyncSummary,
    PortalUser,
    PublisherPage,
    PublisherSlack,
)
from .sync_service import ExternalSyncService

app = FastAPI(title="Publisher Portal MVP")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

sync_service = ExternalSyncService()


@app.on_event("startup")
async def startup_sync_worker() -> None:
    app.state.sync_running = True

    async def loop() -> None:
        interval_seconds = int(os.getenv("SYNC_INTERVAL_SECONDS", "120"))
        while app.state.sync_running:
            try:
                await sync_service.sync_all()
            except Exception:
                pass
            await asyncio.sleep(interval_seconds)

    app.state.sync_task = asyncio.create_task(loop())


@app.on_event("shutdown")
async def stop_sync_worker() -> None:
    app.state.sync_running = False
    task = getattr(app.state, "sync_task", None)
    if task is not None:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task


def get_current_user(authorization: Optional[str] = Header(default=None)) -> PortalUser:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")

    token = authorization.replace("Bearer ", "", 1).strip()
    session = get_session(token)
    if session is None:
        raise HTTPException(status_code=401, detail="Invalid session token")
    return session.user


def require_admin(user: PortalUser = Depends(get_current_user)) -> PortalUser:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user


def get_campaign_or_404(campaign_id: str, user: PortalUser) -> Campaign:
    campaign = get_campaign_for_user(campaign_id=campaign_id, user=user)
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return campaign


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/auth/login", response_model=AuthResponse)
def login(payload: AuthLoginRequest) -> AuthResponse:
    user = authenticate_user(email=payload.email, password=payload.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    session = create_session(user)
    return AuthResponse(token=session.token, user=session.user)


@app.get("/api/auth/me", response_model=PortalUser)
def me(user: PortalUser = Depends(get_current_user)) -> PortalUser:
    return user


@app.get("/api/admin/users", response_model=list[PortalUser])
def list_users(_: PortalUser = Depends(require_admin)) -> list[PortalUser]:
    return sorted((item.user for item in users.values()), key=lambda user: user.email)


@app.post("/api/admin/admin-users", response_model=PortalUser)
def create_admin(payload: CreateAdminRequest, _: PortalUser = Depends(require_admin)) -> PortalUser:
    try:
        return create_admin_user(email=payload.email, display_name=payload.display_name, password=payload.password)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/admin/users", response_model=PortalUser)
def create_portal_user(payload: CreateUserRequest, _: PortalUser = Depends(require_admin)) -> PortalUser:
    try:
        return create_user(
            email=payload.email,
            display_name=payload.display_name,
            password=payload.password,
            role=payload.role,
            publisher_id=payload.publisher_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/admin/publishers", response_model=list[PublisherPage])
def list_publishers(_: PortalUser = Depends(require_admin)) -> list[PublisherPage]:
    return sorted(publisher_pages.values(), key=lambda page: page.name)


@app.post("/api/admin/publishers", response_model=PublisherPage)
def create_publisher(payload: CreatePublisherRequest, _: PortalUser = Depends(require_admin)) -> PublisherPage:
    try:
        return create_publisher_page(
            publisher_id=payload.id,
            name=payload.name,
            legal_name=payload.legal_name,
            dba=payload.dba,
            jornaya_entity_code=payload.jornaya_entity_code,
            pocs=payload.pocs,
            links=payload.links,
            info=payload.info,
            slack_channel_id=payload.slack_channel_id,
            slack_channel_name=payload.slack_channel_name,
            slack_channel_url=payload.slack_channel_url,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/admin/publishers/{publisher_id}/campaigns", response_model=Campaign)
def create_publisher_campaign(
    publisher_id: str,
    payload: CreateCampaignRequest,
    _: PortalUser = Depends(require_admin),
) -> Campaign:
    try:
        return create_campaign(
            campaign_id=payload.id,
            publisher_id=publisher_id,
            name=payload.name,
            start_date=payload.start_date,
            jira_ticket_key=payload.jira_ticket_key,
            jira_ticket_url=payload.jira_ticket_url,
            monday_item_id=payload.monday_item_id,
            monday_item_url=payload.monday_item_url,
            integration_description=payload.integration_description,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/admin/sync/status", response_model=ExternalSyncSummary)
def get_sync_status(_: PortalUser = Depends(require_admin)) -> ExternalSyncSummary:
    return sync_service.summary()


@app.post("/api/admin/sync/run", response_model=ExternalSyncSummary)
async def run_sync_now(_: PortalUser = Depends(require_admin)) -> ExternalSyncSummary:
    await sync_service.sync_all()
    return sync_service.summary()


@app.get("/api/publisher-profile", response_model=PublisherPage)
def get_profile(
    publisher_id: Optional[str] = None,
    user: PortalUser = Depends(get_current_user),
) -> PublisherPage:
    profile = get_publisher_page_for_user(user=user, publisher_id=publisher_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Publisher page not found")
    return profile


@app.put("/api/publisher-profile", response_model=PublisherPage)
def update_profile(
    payload: PublisherPage,
    user: PortalUser = Depends(require_admin),
) -> PublisherPage:
    page = get_publisher_page_for_user(user=user, publisher_id=payload.id)
    if page is None:
        raise HTTPException(status_code=404, detail="Publisher page not found")

    return update_publisher_page(
        publisher_id=payload.id,
        legal_name=payload.legal_name,
        dba=payload.dba,
        jornaya_entity_code=payload.jornaya_entity_code,
        pocs=payload.pocs,
        links=payload.links,
        info=payload.info,
    )


@app.get("/api/publisher-slack", response_model=PublisherSlack)
def get_publisher_slack(
    publisher_id: Optional[str] = None,
    user: PortalUser = Depends(get_current_user),
) -> PublisherSlack:
    slack = get_publisher_slack_for_user(user=user, publisher_id=publisher_id)
    if slack is None:
        raise HTTPException(status_code=404, detail="Publisher Slack channel not found")
    return slack


@app.post("/api/publisher-slack/messages", response_model=PublisherSlack)
async def post_publisher_slack_message(
    payload: CreateMessageRequest,
    publisher_id: Optional[str] = None,
    user: PortalUser = Depends(require_admin),
) -> PublisherSlack:
    if publisher_id is None:
        raise HTTPException(status_code=400, detail="publisher_id is required")
    if publisher_id not in publisher_slack_channels:
        raise HTTPException(status_code=404, detail="Publisher Slack channel not found")

    channel = publisher_slack_channels[publisher_id]
    external_id = await sync_service.publish_slack_message(channel=channel, author=user.display_name, message=payload.message)
    add_publisher_slack_message(
        publisher_id=publisher_id,
        author=user.display_name,
        message=payload.message,
        external_id=f"slack:{external_id}" if external_id else None,
    )
    return publisher_slack_channels[publisher_id]


@app.get("/api/campaigns", response_model=list[Campaign])
def get_campaigns(user: PortalUser = Depends(get_current_user)) -> list[Campaign]:
    return list_campaigns_for_user(user)


@app.get("/api/campaigns/{campaign_id}", response_model=Campaign)
def get_campaign(campaign_id: str, user: PortalUser = Depends(get_current_user)) -> Campaign:
    return get_campaign_or_404(campaign_id=campaign_id, user=user)


@app.patch("/api/campaigns/{campaign_id}/checklist", response_model=Campaign)
def toggle_checklist_item(
    campaign_id: str,
    payload: ChecklistToggleRequest,
    user: PortalUser = Depends(require_admin),
) -> Campaign:
    campaign = get_campaign_or_404(campaign_id=campaign_id, user=user)

    for item in campaign.checklist:
        if item.id == payload.item_id:
            item.completed = payload.completed
            return campaign

    raise HTTPException(status_code=404, detail="Checklist item not found")


@app.post("/api/campaigns/{campaign_id}/integrations/updates", response_model=Campaign)
async def post_integration_update(campaign_id: str, payload: CreateMessageRequest, user: PortalUser = Depends(get_current_user)) -> Campaign:
    campaign = get_campaign_or_404(campaign_id=campaign_id, user=user)
    author = user.display_name
    external_id = await sync_service.publish_integration_update(campaign=campaign, author=author, message=payload.message)
    add_integration_update(
        campaign_id=campaign_id,
        source="publisher" if user.role == "publisher" else "internal",
        author=author,
        message=payload.message,
        external_id=f"jira:{external_id}" if external_id else None,
    )
    return campaign


@app.post("/api/campaigns/{campaign_id}/compliance/updates", response_model=Campaign)
async def post_compliance_update(campaign_id: str, payload: CreateMessageRequest, user: PortalUser = Depends(get_current_user)) -> Campaign:
    campaign = get_campaign_or_404(campaign_id=campaign_id, user=user)
    author = user.display_name
    external_id = await sync_service.publish_compliance_update(campaign=campaign, author=author, message=payload.message)
    add_compliance_update(
        campaign_id=campaign_id,
        source="publisher" if user.role == "publisher" else "internal",
        author=author,
        message=payload.message,
        external_id=f"monday:{external_id}" if external_id else None,
    )
    return campaign


@app.post("/api/campaigns/{campaign_id}/compliance/files", response_model=Campaign)
async def upload_compliance_file(
    campaign_id: str,
    file: UploadFile = File(...),
    user: PortalUser = Depends(require_admin),
) -> Campaign:
    campaign = get_campaign_or_404(campaign_id=campaign_id, user=user)
    content = await file.read()
    add_compliance_attachment(campaign_id=campaign_id, filename=file.filename or "upload.bin", size_bytes=len(content))
    return campaign
