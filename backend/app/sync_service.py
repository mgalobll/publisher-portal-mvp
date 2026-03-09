from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

import httpx

from .data import (
    add_compliance_update,
    add_integration_update,
    add_publisher_slack_message,
    campaigns,
    get_last_sync_at,
    mark_sync_completed,
    publisher_slack_channels,
)
from .models import Campaign, ExternalSyncSummary, PublisherSlack, SyncStatus


@dataclass
class ExternalMessage:
    external_id: str
    author: str
    message: str
    created_at: datetime


class ExternalSyncService:
    def __init__(self) -> None:
        self.jira_base_url = os.getenv("JIRA_BASE_URL", "").rstrip("/")
        self.jira_email = os.getenv("JIRA_EMAIL", "")
        self.jira_api_token = os.getenv("JIRA_API_TOKEN", "")

        self.monday_api_token = os.getenv("MONDAY_API_TOKEN", "")

        self.slack_bot_token = os.getenv("SLACK_BOT_TOKEN", "")
        self.slack_bot_user_id = os.getenv("SLACK_BOT_USER_ID", "")

    def _jira_enabled(self) -> bool:
        return bool(self.jira_base_url and self.jira_email and self.jira_api_token)

    def _monday_enabled(self) -> bool:
        return bool(self.monday_api_token)

    def _slack_enabled(self) -> bool:
        return bool(self.slack_bot_token)

    def summary(self) -> ExternalSyncSummary:
        statuses = [
            SyncStatus(
                provider="jira",
                status="configured" if self._jira_enabled() else "not_configured",
                details="Jira comment sync enabled" if self._jira_enabled() else "Missing JIRA_BASE_URL/JIRA_EMAIL/JIRA_API_TOKEN",
            ),
            SyncStatus(
                provider="monday",
                status="configured" if self._monday_enabled() else "not_configured",
                details="Monday updates sync enabled" if self._monday_enabled() else "Missing MONDAY_API_TOKEN",
            ),
            SyncStatus(
                provider="slack",
                status="configured" if self._slack_enabled() else "not_configured",
                details="Slack thread sync enabled" if self._slack_enabled() else "Missing SLACK_BOT_TOKEN",
            ),
        ]
        return ExternalSyncSummary(statuses=statuses, last_sync_at=get_last_sync_at())

    async def publish_integration_update(self, campaign: Campaign, author: str, message: str) -> Optional[str]:
        if not self._jira_enabled():
            return None
        return await self._post_jira_comment(campaign.integration.jira_ticket_key, f"{author}: {message}")

    async def publish_compliance_update(self, campaign: Campaign, author: str, message: str) -> Optional[str]:
        if not self._monday_enabled():
            return None
        return await self._post_monday_update(campaign.compliance.monday_item_id, f"{author}: {message}")

    async def publish_slack_message(self, channel: PublisherSlack, author: str, message: str) -> Optional[str]:
        if not self._slack_enabled():
            return None
        return await self._post_slack_message(channel.channel_id, f"{author}: {message}")

    async def sync_all(self) -> None:
        for campaign in campaigns.values():
            await self._sync_campaign(campaign)

        for channel in publisher_slack_channels.values():
            await self._sync_slack_channel(channel)

        mark_sync_completed()

    async def _sync_campaign(self, campaign: Campaign) -> None:
        if self._jira_enabled():
            messages = await self._get_jira_comments(campaign.integration.jira_ticket_key)
            for item in messages:
                add_integration_update(
                    campaign_id=campaign.id,
                    source="internal",
                    author=item.author,
                    message=item.message,
                    external_id=f"jira:{item.external_id}",
                    created_at=item.created_at,
                )

        if self._monday_enabled():
            messages = await self._get_monday_updates(campaign.compliance.monday_item_id)
            for item in messages:
                add_compliance_update(
                    campaign_id=campaign.id,
                    source="internal",
                    author=item.author,
                    message=item.message,
                    external_id=f"monday:{item.external_id}",
                    created_at=item.created_at,
                )

    async def _sync_slack_channel(self, channel: PublisherSlack) -> None:
        if not self._slack_enabled():
            return
        messages = await self._get_slack_messages(channel.channel_id)
        for item in messages:
            add_publisher_slack_message(
                publisher_id=channel.publisher_id,
                author=item.author,
                message=item.message,
                external_id=f"slack:{item.external_id}",
                created_at=item.created_at,
            )

    async def _post_jira_comment(self, ticket_key: str, comment_body: str) -> Optional[str]:
        url = f"{self.jira_base_url}/rest/api/3/issue/{ticket_key}/comment"
        auth = (self.jira_email, self.jira_api_token)
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(url, auth=auth, json={"body": comment_body})
            if response.status_code >= 400:
                return None
            payload = response.json()
            return payload.get("id")

    async def _get_jira_comments(self, ticket_key: str) -> list[ExternalMessage]:
        url = f"{self.jira_base_url}/rest/api/3/issue/{ticket_key}/comment"
        auth = (self.jira_email, self.jira_api_token)
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(url, auth=auth)
            if response.status_code >= 400:
                return []
            payload = response.json()

        comments = payload.get("comments", [])
        results: list[ExternalMessage] = []
        for entry in comments:
            external_id = str(entry.get("id"))
            body = entry.get("body")
            if isinstance(body, dict):
                message = self._flatten_jira_body(body)
            else:
                message = str(body or "")
            created_at = self._parse_datetime(entry.get("created"))
            author = entry.get("author", {}).get("displayName", "Jira User")
            results.append(
                ExternalMessage(
                    external_id=external_id,
                    author=author,
                    message=message,
                    created_at=created_at,
                )
            )
        return results

    async def _post_monday_update(self, item_id: str, text: str) -> Optional[str]:
        query = "mutation ($itemId: ID!, $body: String!) { create_update(item_id: $itemId, body: $body) { id } }"
        payload = {
            "query": query,
            "variables": {"itemId": item_id, "body": text},
        }
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(
                "https://api.monday.com/v2",
                headers={"Authorization": self.monday_api_token},
                json=payload,
            )
            if response.status_code >= 400:
                return None
            result = response.json()
            return result.get("data", {}).get("create_update", {}).get("id")

    async def _get_monday_updates(self, item_id: str) -> list[ExternalMessage]:
        query = (
            "query ($itemIds: [ID!]) { items(ids: $itemIds) { updates { id body_text created_at creator { name } } } }"
        )
        payload = {
            "query": query,
            "variables": {"itemIds": [item_id]},
        }
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(
                "https://api.monday.com/v2",
                headers={"Authorization": self.monday_api_token},
                json=payload,
            )
            if response.status_code >= 400:
                return []
            result = response.json()

        updates = result.get("data", {}).get("items", [])
        if not updates:
            return []

        results: list[ExternalMessage] = []
        for entry in updates[0].get("updates", []):
            results.append(
                ExternalMessage(
                    external_id=str(entry.get("id")),
                    author=entry.get("creator", {}).get("name", "Monday User"),
                    message=entry.get("body_text", ""),
                    created_at=self._parse_datetime(entry.get("created_at")),
                )
            )
        return results

    async def _post_slack_message(self, channel_id: str, text: str) -> Optional[str]:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(
                "https://slack.com/api/chat.postMessage",
                headers={"Authorization": f"Bearer {self.slack_bot_token}"},
                json={"channel": channel_id, "text": text},
            )
            payload = response.json()
            if response.status_code >= 400 or not payload.get("ok"):
                return None
            return str(payload.get("ts"))

    async def _get_slack_messages(self, channel_id: str) -> list[ExternalMessage]:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(
                "https://slack.com/api/conversations.history",
                headers={"Authorization": f"Bearer {self.slack_bot_token}"},
                params={"channel": channel_id, "limit": 50},
            )
            payload = response.json()
            if response.status_code >= 400 or not payload.get("ok"):
                return []

        results: list[ExternalMessage] = []
        for entry in payload.get("messages", []):
            text = entry.get("text", "")
            external_id = str(entry.get("ts", ""))
            user = entry.get("user") or entry.get("username") or "Slack User"
            if self.slack_bot_user_id and user == self.slack_bot_user_id:
                continue
            ts = entry.get("ts")
            created_at = datetime.fromtimestamp(float(ts), tz=timezone.utc) if ts else datetime.now(tz=timezone.utc)
            results.append(
                ExternalMessage(
                    external_id=external_id,
                    author=str(user),
                    message=text,
                    created_at=created_at,
                )
            )
        return results

    @staticmethod
    def _parse_datetime(value: Optional[str]) -> datetime:
        if not value:
            return datetime.now(tz=timezone.utc)
        if value.endswith("Z"):
            value = value.replace("Z", "+00:00")
        try:
            dt = datetime.fromisoformat(value)
        except ValueError:
            return datetime.now(tz=timezone.utc)
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt

    @staticmethod
    def _flatten_jira_body(body: dict) -> str:
        nodes = body.get("content", [])
        chunks: list[str] = []
        for node in nodes:
            for line in node.get("content", []):
                text = line.get("text")
                if text:
                    chunks.append(text)
        return " ".join(chunks)
