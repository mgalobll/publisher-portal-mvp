from __future__ import annotations

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .data import (
    add_compliance_attachment,
    add_compliance_update,
    add_integration_update,
    add_publisher_slack_message,
    campaigns,
    publisher_profile,
    publisher_slack,
)
from .models import Campaign, ChecklistToggleRequest, CreateMessageRequest, PublisherProfile, PublisherSlack

app = FastAPI(title="Publisher Portal MVP")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/publisher-profile", response_model=PublisherProfile)
def get_profile() -> PublisherProfile:
    return publisher_profile


@app.put("/api/publisher-profile", response_model=PublisherProfile)
def update_profile(payload: PublisherProfile) -> PublisherProfile:
    publisher_profile.legal_name = payload.legal_name
    publisher_profile.dba = payload.dba
    publisher_profile.jornaya_entity_code = payload.jornaya_entity_code
    publisher_profile.pocs = payload.pocs
    return publisher_profile


@app.get("/api/publisher-slack", response_model=PublisherSlack)
def get_publisher_slack() -> PublisherSlack:
    return publisher_slack


@app.post("/api/publisher-slack/messages", response_model=PublisherSlack)
def post_publisher_slack_message(payload: CreateMessageRequest) -> PublisherSlack:
    add_publisher_slack_message(author=payload.author, message=payload.message)
    return publisher_slack


@app.get("/api/campaigns", response_model=list[Campaign])
def get_campaigns() -> list[Campaign]:
    return sorted(campaigns.values(), key=lambda c: c.start_date, reverse=True)


@app.get("/api/campaigns/{campaign_id}", response_model=Campaign)
def get_campaign(campaign_id: str) -> Campaign:
    campaign = campaigns.get(campaign_id)
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return campaign


@app.patch("/api/campaigns/{campaign_id}/checklist", response_model=Campaign)
def toggle_checklist_item(campaign_id: str, payload: ChecklistToggleRequest) -> Campaign:
    campaign = campaigns.get(campaign_id)
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campaign not found")

    for item in campaign.checklist:
        if item.id == payload.item_id:
            item.completed = payload.completed
            return campaign

    raise HTTPException(status_code=404, detail="Checklist item not found")


@app.post("/api/campaigns/{campaign_id}/integrations/updates", response_model=Campaign)
def post_integration_update(campaign_id: str, payload: CreateMessageRequest) -> Campaign:
    campaign = campaigns.get(campaign_id)
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campaign not found")

    add_integration_update(
        campaign_id=campaign_id,
        source="publisher",
        author=payload.author,
        message=payload.message,
    )
    return campaign


@app.post("/api/campaigns/{campaign_id}/integrations/updates/internal", response_model=Campaign)
def post_internal_integration_update(campaign_id: str, payload: CreateMessageRequest) -> Campaign:
    campaign = campaigns.get(campaign_id)
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campaign not found")

    add_integration_update(
        campaign_id=campaign_id,
        source="internal",
        author=payload.author,
        message=payload.message,
    )
    return campaign


@app.post("/api/campaigns/{campaign_id}/compliance/updates", response_model=Campaign)
def post_compliance_update(campaign_id: str, payload: CreateMessageRequest) -> Campaign:
    campaign = campaigns.get(campaign_id)
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campaign not found")

    add_compliance_update(
        campaign_id=campaign_id,
        source="publisher",
        author=payload.author,
        message=payload.message,
    )
    return campaign


@app.post("/api/campaigns/{campaign_id}/compliance/updates/internal", response_model=Campaign)
def post_internal_compliance_update(campaign_id: str, payload: CreateMessageRequest) -> Campaign:
    campaign = campaigns.get(campaign_id)
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campaign not found")

    add_compliance_update(
        campaign_id=campaign_id,
        source="internal",
        author=payload.author,
        message=payload.message,
    )
    return campaign


@app.post("/api/campaigns/{campaign_id}/compliance/files", response_model=Campaign)
async def upload_compliance_file(campaign_id: str, file: UploadFile = File(...)) -> Campaign:
    campaign = campaigns.get(campaign_id)
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campaign not found")

    content = await file.read()
    add_compliance_attachment(campaign_id=campaign_id, filename=file.filename or "upload.bin", size_bytes=len(content))
    return campaign
