"""Content calendar CRUD router (H-8)."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db, set_rls_user
from app.core.errors import NotFoundError
from app.modules.auth.deps import get_current_user
from app.modules.auth.models import User
from app.modules.tracking.models import CalendarItem

calendar_router = APIRouter(prefix="/calendar", tags=["calendar"])


class CalendarItemCreate(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    platform: str = Field(default="youtube", pattern="^(youtube|instagram|other)$")
    scheduled_at: datetime
    status: str = Field(default="planned", pattern="^(planned|drafted|published|skipped)$")
    notes: str | None = Field(default=None, max_length=1000)


class CalendarItemPatch(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=240)
    scheduled_at: datetime | None = None
    status: str | None = Field(default=None, pattern="^(planned|drafted|published|skipped)$")
    notes: str | None = Field(default=None, max_length=1000)


class CalendarItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    platform: str
    scheduled_at: datetime
    status: str
    notes: str | None
    created_at: datetime


@calendar_router.get("/items", response_model=list[CalendarItemResponse])
def list_calendar_items(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[CalendarItemResponse]:
    set_rls_user(db, user.id)
    rows = list(
        db.scalars(
            select(CalendarItem)
            .where(CalendarItem.user_id == user.id)
            .order_by(CalendarItem.scheduled_at.asc())
        )
    )
    return [CalendarItemResponse.model_validate(r) for r in rows]


@calendar_router.post("/items", response_model=CalendarItemResponse)
def create_calendar_item(
    payload: CalendarItemCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CalendarItemResponse:
    set_rls_user(db, user.id)
    item = CalendarItem(
        user_id=user.id,
        title=payload.title,
        platform=payload.platform,
        scheduled_at=payload.scheduled_at,
        status=payload.status,
        notes=payload.notes,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return CalendarItemResponse.model_validate(item)


@calendar_router.patch("/items/{item_id}", response_model=CalendarItemResponse)
def patch_calendar_item(
    item_id: str,
    payload: CalendarItemPatch,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CalendarItemResponse:
    set_rls_user(db, user.id)
    item = db.scalar(
        select(CalendarItem).where(CalendarItem.id == item_id, CalendarItem.user_id == user.id)
    )
    if item is None:
        raise NotFoundError("Calendar item not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(item, k, v)
    db.commit()
    db.refresh(item)
    return CalendarItemResponse.model_validate(item)


@calendar_router.delete("/items/{item_id}")
def delete_calendar_item(
    item_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    set_rls_user(db, user.id)
    item = db.scalar(
        select(CalendarItem).where(CalendarItem.id == item_id, CalendarItem.user_id == user.id)
    )
    if item is None:
        raise NotFoundError("Calendar item not found.")
    db.delete(item)
    db.commit()
    return {"status": "deleted"}
