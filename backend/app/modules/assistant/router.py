"""HTTP router for /conversations/* with optional SSE streaming (G-7)."""

from __future__ import annotations

import json
from collections.abc import Iterator

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.modules.assistant import service
from app.modules.assistant.schemas import (
    ConversationCreateRequest,
    ConversationDetailResponse,
    ConversationResponse,
    MessageCreateRequest,
    MessageResponse,
)
from app.modules.auth.deps import get_current_user
from app.modules.auth.models import User

assistant_router = APIRouter(prefix="/conversations", tags=["assistant"])


@assistant_router.get("", response_model=list[ConversationResponse])
def list_conversations(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ConversationResponse]:
    return service.list_conversations(db, user_id=user.id)


@assistant_router.post("", response_model=ConversationResponse)
def create_conversation(
    payload: ConversationCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConversationResponse:
    return service.create_conversation(
        db, user_id=user.id, title=payload.title, language=payload.language
    )


@assistant_router.get("/{conversation_id}", response_model=ConversationDetailResponse)
def get_conversation(
    conversation_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConversationDetailResponse:
    return service.get_conversation_detail(db, user_id=user.id, conversation_id=conversation_id)


@assistant_router.post("/{conversation_id}/messages", response_model=MessageResponse)
def post_message(
    conversation_id: str,
    payload: MessageCreateRequest,
    stream: bool = Query(default=False),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse | StreamingResponse:
    msg = service.send_assistant_message(
        db,
        user_id=user.id,
        plan_tier=user.plan_tier,
        conversation_id=conversation_id,
        content=payload.content,
        language_override=payload.language,
    )
    if not stream:
        return msg

    def _sse_iter() -> Iterator[str]:
        words = msg.content.split(" ")
        for w in words:
            yield f"data: {json.dumps({'delta': w + ' '})}\n\n"
        yield f"data: {json.dumps({'done': True, 'message': msg.model_dump(mode='json')})}\n\n"

    return StreamingResponse(_sse_iter(), media_type="text/event-stream")
