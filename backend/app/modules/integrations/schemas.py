"""Pydantic schemas for integrations and CSV uploads."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class ChannelSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    platform: str
    handle: str
    title: str
    provenance: str


class ConnectedAccountResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    platform: str
    external_id: str
    scopes: list[str]
    status: str
    provenance: str
    last_synced_at: datetime | None
    error_reason: str | None
    channels: list[ChannelSummary] = []


class IntegrationsOverviewResponse(BaseModel):
    mode: str
    feature_instagram: bool
    accounts: list[ConnectedAccountResponse]


class ConnectStartResponse(BaseModel):
    platform: str
    mode: str
    auth_url: str
    state: str


class SyncResponse(BaseModel):
    account_id: str
    channel_id: str
    status: str
    provenance: str
    items_synced: int


class DisconnectResponse(BaseModel):
    account_id: str
    status: str
    data_deleted: bool


class CSVUploadResponse(BaseModel):
    channel_id: str
    account_id: str
    platform: str
    provenance: str
    rows_imported: int


class AvailabilityResponse(BaseModel):
    platforms: dict[str, dict[str, dict[str, Any]]]
