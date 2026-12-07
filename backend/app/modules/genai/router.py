"""HTTP routers for GenAI recommendation generators, comment analysis, weekly brief, and quota."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.modules.auth.deps import get_current_user
from app.modules.auth.models import User
from app.modules.genai import generators
from app.modules.genai.client import get_user_ai_usage

genai_rec_router = APIRouter(prefix="/recommendations", tags=["recommendations"])
genai_router = APIRouter(prefix="/genai", tags=["genai"])


class GeneratorRequest(BaseModel):
    topic: str = Field(default="", max_length=200)


class CommentAnalyseRequest(BaseModel):
    query: str = Field(default="", max_length=200)


@genai_rec_router.post("/titles")
def gen_titles(
    payload: GeneratorRequest | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return generators.generate_grounded_recommendations(
        db,
        user_id=user.id,
        plan_tier=user.plan_tier,
        kind="titles",
        topic=payload.topic if payload else "",
    )


@genai_rec_router.post("/descriptions")
def gen_descriptions(
    payload: GeneratorRequest | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return generators.generate_grounded_recommendations(
        db,
        user_id=user.id,
        plan_tier=user.plan_tier,
        kind="descriptions",
        topic=payload.topic if payload else "",
    )


@genai_rec_router.post("/tags")
def gen_tags(
    payload: GeneratorRequest | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return generators.generate_grounded_recommendations(
        db,
        user_id=user.id,
        plan_tier=user.plan_tier,
        kind="tags",
        topic=payload.topic if payload else "",
    )


@genai_rec_router.post("/ideas")
def gen_ideas(
    payload: GeneratorRequest | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return generators.generate_grounded_recommendations(
        db,
        user_id=user.id,
        plan_tier=user.plan_tier,
        kind="ideas",
        topic=payload.topic if payload else "",
    )


@genai_rec_router.post("/thumbnail-tips")
def gen_thumbnail_tips(
    payload: GeneratorRequest | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return generators.generate_grounded_recommendations(
        db,
        user_id=user.id,
        plan_tier=user.plan_tier,
        kind="thumbnail-tips",
        topic=payload.topic if payload else "",
    )


@genai_rec_router.post("/posting-times")
def gen_posting_times(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return generators.generate_grounded_recommendations(
        db,
        user_id=user.id,
        plan_tier=user.plan_tier,
        kind="posting-times",
    )


@genai_router.post("/comments/analyse")
def analyse_comments(
    payload: CommentAnalyseRequest | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return generators.analyse_comments(
        db,
        user_id=user.id,
        plan_tier=user.plan_tier,
        query=payload.query if payload else "",
    )


@genai_router.get("/weekly-brief")
def weekly_brief(
    language: str = Query(default="en", pattern="^(en|hi|mr|hinglish)$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return generators.generate_weekly_brief(
        db,
        user_id=user.id,
        plan_tier=user.plan_tier,
        language=language,
    )


@genai_router.get("/usage")
def ai_usage(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return get_user_ai_usage(db, user_id=user.id, plan_tier=user.plan_tier)
