"""Grounded GenAI recommendation generators, comment analysis, and weekly brief."""

from __future__ import annotations

import json
from typing import Any

import pandas as pd
from sqlalchemy.orm import Session

from app.core.db import set_rls_user
from app.modules.analytics.service import get_analytics_overview, get_channel_content_items
from app.modules.assistant.tools import tool_search_comments
from app.modules.diagnosis.service import list_findings_for_user
from app.modules.genai.client import LLMClient, check_and_consume_ai_quota
from app.modules.genai.grounding import scrub_banned_claims
from app.modules.genai.prompts import load_prompt
from app.modules.tracking.models import Recommendation


def _save_recommendations(
    db: Session,
    *,
    user_id: str,
    channel_id: str | None,
    kind: str,
    items: list[dict[str, str]],
) -> list[dict[str, Any]]:
    set_rls_user(db, user_id)
    saved: list[dict[str, Any]] = []
    for it in items:
        row = Recommendation(
            user_id=user_id,
            channel_id=channel_id,
            kind=kind,
            text=scrub_banned_claims(it["text"]),
            why=it["why"],
            status="new",
        )
        db.add(row)
        db.flush()
        saved.append(
            {
                "id": row.id,
                "kind": row.kind,
                "text": row.text,
                "why": row.why,
                "status": row.status,
            }
        )
    db.commit()
    return saved


def generate_grounded_recommendations(
    db: Session,
    *,
    user_id: str,
    plan_tier: str,
    kind: str,
    topic: str = "",
    llm_client: LLMClient | None = None,
) -> dict[str, Any]:
    """Generate titles, descriptions, tags, ideas, thumbnail tips, or posting times from history."""
    ov = get_analytics_overview(db, user_id=user_id)
    items = get_channel_content_items(db, user_id=user_id)
    top_items = sorted(items, key=lambda x: x.views, reverse=True)[:3]
    top_titles = [t.title for t in top_items]
    focus_topic = topic.strip() or (top_titles[0] if top_titles else "your recent creator topic")

    why_ctx = (
        f'Based on your top video "{top_titles[0]}" ({top_items[0].views} views).'
        if top_items
        else "Based on your starter creator profile (connect a channel for deeper history)."
    )

    suggestions: list[dict[str, str]] = []
    if kind == "titles":
        suggestions = [
            {
                "text": f"3 Mistakes Beginners Make With {focus_topic[:45]}",
                "why": f"{why_ctx} Numbered mistake hooks outperformed generic titles.",
            },
            {
                "text": f"How I Tested {focus_topic[:45]} Step by Step",
                "why": f"{why_ctx} Clear promise + concrete setup drives higher click intent.",
            },
        ]
    elif kind == "descriptions":
        suggestions = [
            {
                "text": (
                    f"In this breakdown of {focus_topic}, I share the exact workflow I tested, "
                    "what failed first, and the settings you can copy.\n\n"
                    "00:00 What we tested\n00:45 Key setup\n03:10 Results"
                ),
                "why": f"{why_ctx} Adding chapters helps viewers jump straight to value.",
            }
        ]
    elif kind == "tags":
        suggestions = [
            {
                "text": f"#{focus_topic.replace(' ', '')[:20]} #CreatorWorkflow #BeginnerTips",
                "why": f"{why_ctx} Focused 3-tag set without keyword stuffing.",
            }
        ]
    elif kind == "ideas":
        suggestions = [
            {
                "text": f"Before vs After: Improving {focus_topic[:45]} in One Week",
                "why": f"{why_ctx} Builds directly on your highest-view topic cluster.",
            },
            {
                "text": f"Audience Q&A: Answering Your Top Questions About {focus_topic[:38]}",
                "why": f"{why_ctx} Turns viewer comments into an interactive follow-up.",
            },
        ]
    elif kind == "thumbnail-tips":
        suggestions = [
            {
                "text": (
                    "Use 3-4 high-contrast words, a clear focal subject, and avoid small text "
                    "that becomes unreadable on mobile."
                ),
                "why": f"{why_ctx} Improves readability at 360px mobile thumbnail sizes.",
            }
        ]
    elif kind == "posting-times":
        if len(items) < 6:
            suggestions = [
                {
                    "text": (
                        "Not enough uploads yet for a statistically reliable posting slot — "
                        "aim for a consistent weekly slot first."
                    ),
                    "why": (
                        "Fewer than 6 videos available; sparse time slots cannot be "
                        "judged reliably."
                    ),
                }
            ]
        else:
            df = pd.DataFrame([{"published_at": i.published_at, "views": i.views} for i in items])
            df["day"] = pd.to_datetime(df["published_at"], utc=True).dt.day_name()
            df["hour_slot"] = (pd.to_datetime(df["published_at"], utc=True).dt.hour // 4) * 4
            grouped = (
                df.groupby(["day", "hour_slot"])["views"].agg(["count", "median"]).reset_index()
            )
            qualified = grouped[grouped["count"] >= 2].sort_values("median", ascending=False)
            if qualified.empty:
                suggestions = [
                    {
                        "text": (
                            "Your uploads are spread across many slots (<2 per slot). "
                            "Pick 2 repeatable days/times to test."
                        ),
                        "why": "Sparse posting slots are greyed out rather than guessed.",
                    }
                ]
            else:
                best = qualified.iloc[0]
                slot_start = int(best["hour_slot"])
                suggestions = [
                    {
                        "text": (
                            f"Best historical slot: {best['day']} "
                            f"{slot_start:02d}:00-{slot_start + 4:02d}:00 UTC"
                        ),
                        "why": (
                            f"Based on {int(best['count'])} uploads in this slot "
                            f"(median {int(best['median'])} views). "
                            "Past pattern only, not a guarantee."
                        ),
                    }
                ]

    client = llm_client or LLMClient()
    llm_res = client.generate(
        system_prompt=load_prompt("generators_v1.txt"),
        user_prompt=json.dumps(
            {"kind": kind, "top_titles": top_titles, "suggestions": suggestions}
        ),
        fast=True,
        fake_response=json.dumps(suggestions),
    )
    check_and_consume_ai_quota(
        db,
        user_id=user_id,
        plan_tier=plan_tier,
        tokens_in=llm_res.tokens_in,
        tokens_out=llm_res.tokens_out,
    )

    saved = _save_recommendations(
        db,
        user_id=user_id,
        channel_id=ov.channel.id if ov.channel else None,
        kind=kind,
        items=suggestions,
    )
    return {"kind": kind, "is_demo": ov.is_demo, "items": saved}


def analyse_comments(
    db: Session,
    *,
    user_id: str,
    plan_tier: str,
    query: str = "",
    llm_client: LLMClient | None = None,
) -> dict[str, Any]:
    res = tool_search_comments(db, user_id=user_id, query=query, limit=12)
    if not res.get("available"):
        return {
            "available": False,
            "themes": [],
            "viewer_questions": [],
            "sentiment": "neutral",
            "injection_attempts_neutralized": 0,
        }

    client = llm_client or LLMClient()
    llm_res = client.generate(
        system_prompt=load_prompt("assistant_v1.txt"),
        user_prompt=(
            f"Summarize themes from these delimited comments: {json.dumps(res['comments'])}"
        ),
        fast=True,
        fake_response="Themes: audio clarity, editing workflow requests, lighting setup questions.",
    )
    check_and_consume_ai_quota(
        db,
        user_id=user_id,
        plan_tier=plan_tier,
        tokens_in=llm_res.tokens_in,
        tokens_out=llm_res.tokens_out,
    )
    return {
        "available": True,
        "summary": scrub_banned_claims(llm_res.text),
        "positive_mentions": res["positive_mentions"],
        "viewer_questions": res["viewer_questions"],
        "injection_attempts_neutralized": res["injection_attempts_neutralized"],
    }


def generate_weekly_brief(
    db: Session,
    *,
    user_id: str,
    plan_tier: str,
    language: str = "en",
    llm_client: LLMClient | None = None,
) -> dict[str, Any]:
    ov = get_analytics_overview(db, user_id=user_id, days=7)
    findings = list_findings_for_user(db, user_id=user_id)
    if ov.channel is None:
        return {
            "available": False,
            "is_demo": False,
            "language": language,
            "summary": "Connect a channel or upload CSV data to receive your weekly brief.",
        }

    top_action = (
        findings.findings[0].action
        if findings.findings
        else "Keep your current upload cadence and review your best-performing video."
    )
    if language == "hi":
        draft = (
            f"साप्ताहिक सारांश ({ov.channel.title}): पिछले 7 दिनों में {ov.current.views} views "
            f"और {ov.current.uploads_count} uploads दर्ज हुए। अगला कदम: {top_action}"
        )
    elif language == "mr":
        draft = (
            f"साप्ताहिक सारांश ({ov.channel.title}): मागील 7 दिवसांत {ov.current.views} views "
            f"आणि {ov.current.uploads_count} uploads नोंदवले गेले. पुढचे पाऊल: {top_action}"
        )
    elif language == "hinglish":
        draft = (
            f"Weekly Brief ({ov.channel.title}): Last 7 days mein {ov.current.views} views "
            f"aur {ov.current.uploads_count} uploads hue. Next step: {top_action}"
        )
    else:
        draft = (
            f"Weekly Brief for {ov.channel.title}: {ov.current.views} views across "
            f"{ov.current.uploads_count} uploads in the last 7 days "
            f"(Health Score {findings.health_score.total_score}/100). Next step: {top_action}"
        )

    client = llm_client or LLMClient()
    llm_res = client.generate(
        system_prompt=load_prompt("weekly_brief_v1.txt"),
        user_prompt=draft,
        fast=True,
        fake_response=draft,
    )
    check_and_consume_ai_quota(
        db,
        user_id=user_id,
        plan_tier=plan_tier,
        tokens_in=llm_res.tokens_in,
        tokens_out=llm_res.tokens_out,
    )

    return {
        "available": True,
        "is_demo": ov.is_demo,
        "language": language,
        "summary": scrub_banned_claims(llm_res.text),
        "caveat": "Summary reflects observed metrics from your latest synced snapshots.",
    }
