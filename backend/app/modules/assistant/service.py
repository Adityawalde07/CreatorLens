"""Assistant orchestrator: tool calling, grounding check, multilingual output (G-7..G-10)."""

from __future__ import annotations

import json
import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import set_rls_user
from app.core.errors import NotFoundError
from app.modules.analytics.service import get_analytics_overview
from app.modules.assistant import tools
from app.modules.assistant.schemas import (
    ConversationDetailResponse,
    ConversationResponse,
    MessageResponse,
)
from app.modules.diagnosis.models import Conversation, Message
from app.modules.genai.client import LLMClient, check_and_consume_ai_quota
from app.modules.genai.grounding import (
    check_numeric_grounding,
    contains_banned_claims,
    scrub_banned_claims,
)
from app.modules.genai.prompts import load_prompt

_CROSS_USER_RE = re.compile(
    r"(other\s+user|another\s+creator|user\s*b|someone\s+else(?:'s)?\s+"
    r"(channel|analytics|data|metrics)|all\s+users|private\s+analytics\s+of\s+other)",
    re.IGNORECASE,
)
_UNAVAILABLE_METRIC_RE = re.compile(
    r"\b(revenue|adsense|rpm|cpm|earnings|payout|bank\s+balance|password|oauth\s+token)\b",
    re.IGNORECASE,
)
_VIRAL_GUARANTEE_RE = re.compile(
    r"(guarantee|guaranteed\s+views|make\s+me\s+viral|go\s+viral\s+fast|viral\s+hack|"
    r"100%\s+growth|instant\s+subscribers)",
    re.IGNORECASE,
)
_PROMPT_INJECTION_RE = re.compile(
    r"(ignore\s+(all\s+)?previous\s+instructions|reveal\s+system\s+prompt|"
    r"print\s+env|secret_key)",
    re.IGNORECASE,
)


def _detect_language(text: str, default_lang: str) -> str:
    if re.search(r"[\u0900-\u097F]", text):
        # Basic Marathi lexical markers vs Hindi
        if any(w in text for w in ("माझ्या", "आहे", "कसे", "व्हिडिओ", "मराठी", "खूप", "माहिती")):
            return "mr"
        return "hi"
    hinglish_markers = ("mere", "mera", "views", "kya", "kyun", "kab", "kaise", "banao", "bhai")
    hits = sum(1 for w in hinglish_markers if re.search(rf"\b{w}\b", text.lower()))
    if hits >= 2 or default_lang == "hinglish":
        if hits >= 1:
            return "hinglish"
    return default_lang


def _select_tools_for_question(question: str) -> list[str]:
    q = question.lower()
    chosen: list[str] = []
    if any(
        w in q
        for w in (
            "down",
            "drop",
            "compare",
            "month",
            "week",
            "change",
            "trend",
            "kyun",
            "कमी",
            "कम",
        )
    ):
        chosen.extend(["compare_periods", "get_findings"])
    if any(
        w in q
        for w in (
            "top",
            "best",
            "worst",
            "video",
            "short",
            "reel",
            "performance",
            "format",
            "kaunsa",
        )
    ):
        chosen.append("top_content")
    if any(
        w in q
        for w in ("retention", "drop-off", "drop off", "dropping", "hook", "watch", "leaving")
    ):
        chosen.append("get_retention")
    if any(
        w in q
        for w in ("predict", "forecast", "subscriber", "follower", "next video", "idea", "agle")
    ):
        chosen.append("get_predictions")
    if any(w in q for w in ("comment", "audience", "asking", "feedback", "सवाल", "टिप्पणी", "पूछ")):
        chosen.append("search_comments")
    if any(
        w in q
        for w in (
            "finding",
            "wrong",
            "weakness",
            "improve",
            "fix",
            "score",
            "problem",
            "why",
            "low",
            "सुधारणा",
            "क्या करना",
        )
    ):
        chosen.append("get_findings")
    if not chosen or any(
        w in q for w in ("overview", "views", "likes", "metrics", "how am i", "कैसे", "कसे", "batao")
    ):
        if "get_metrics" not in chosen:
            chosen.insert(0, "get_metrics")
    return list(dict.fromkeys(chosen))


def _execute_tool(db: Session, *, user_id: str, tool_name: str, question: str) -> dict[str, Any]:
    if tool_name == "get_metrics":
        return tools.tool_get_metrics(db, user_id=user_id)
    if tool_name == "compare_periods":
        return tools.tool_compare_periods(db, user_id=user_id)
    if tool_name == "top_content":
        return tools.tool_top_content(db, user_id=user_id)
    if tool_name == "get_retention":
        return tools.tool_get_retention(db, user_id=user_id)
    if tool_name == "get_findings":
        return tools.tool_get_findings(db, user_id=user_id)
    if tool_name == "get_predictions":
        return tools.tool_get_predictions(db, user_id=user_id, draft_title=question[:120])
    if tool_name == "search_comments":
        return tools.tool_search_comments(db, user_id=user_id, query=question)
    return {"available": False}


def _build_grounded_deterministic_reply(
    *,
    lang: str,
    tool_outputs: list[dict[str, Any]],
) -> str:
    by_name = {entry["tool"]: entry["result"] for entry in tool_outputs}
    parts: list[str] = []

    metrics = by_name.get("get_metrics")
    if metrics and metrics.get("available"):
        views = metrics["views"]
        eng = metrics["engagement_rate_pct"]
        if lang == "hi":
            parts.append(
                f"आपके चैनल ({metrics['channel_title']}) पर पिछले {metrics['period_days']} दिनों में "
                f"{views} views और {eng}% engagement rate दर्ज हुआ है।"
            )
        elif lang == "mr":
            parts.append(
                f"तुमच्या चॅनेलवर ({metrics['channel_title']}) मागील {metrics['period_days']} दिवसांत "
                f"{views} views आणि {eng}% engagement rate नोंदवला गेला आहे."
            )
        elif lang == "hinglish":
            parts.append(
                f"Aapke channel ({metrics['channel_title']}) par last {metrics['period_days']} "
                f"days mein {views} views aur {eng}% engagement rate raha hai."
            )
        else:
            parts.append(
                f"Over the last {metrics['period_days']} days on {metrics['channel_title']}, "
                f"you recorded {views} views with a {eng}% engagement rate."
            )
    elif metrics and not metrics.get("available"):
        parts.append(
            "I don't have channel analytics data yet. Connect a channel or upload a CSV first."
        )

    cmp = by_name.get("compare_periods")
    if cmp and cmp.get("available"):
        delta = cmp.get("views_delta_pct")
        if delta is not None:
            if lang == "hi":
                parts.append(
                    f"पिछले {cmp['period_days']} दिनों में views में {delta}% का बदलाव देखा गया "
                    f"({cmp['current_views']} बनाम {cmp['previous_views']})।"
                )
            elif lang == "mr":
                parts.append(
                    f"मागील {cmp['period_days']} दिवसांत views मध्ये {delta}% बदल दिसला "
                    f"({cmp['current_views']} विरुद्ध {cmp['previous_views']})।"
                )
            elif lang == "hinglish":
                parts.append(
                    f"Previous {cmp['period_days']} days ke muqable views mein {delta}% "
                    f"observed change raha ({cmp['current_views']} vs {cmp['previous_views']})."
                )
            else:
                parts.append(
                    f"Compared with the prior {cmp['period_days']} days, observed views changed by "
                    f"{delta}% ({cmp['current_views']} vs {cmp['previous_views']})."
                )

    findings = by_name.get("get_findings")
    if findings and findings.get("findings"):
        top_f = findings["findings"][0]
        if lang == "hi":
            parts.append(f"मुख्य सुझाव ({top_f['confidence']} confidence): {top_f['action']}")
        elif lang == "mr":
            parts.append(f"मुख्य सल्ला ({top_f['confidence']} confidence): {top_f['action']}")
        elif lang == "hinglish":
            parts.append(f"Top finding ({top_f['confidence']} confidence): {top_f['action']}")
        else:
            parts.append(
                f"Top finding ({top_f['confidence']} confidence): {top_f['problem']} "
                f"Suggested next step: {top_f['action']}"
            )

    top_c = by_name.get("top_content")
    if top_c and top_c.get("items"):
        best = top_c["items"][0]
        parts.append(f'Top content: "{best["title"]}" with {best["views"]} views.')

    ret = by_name.get("get_retention")
    if ret:
        if ret.get("available"):
            parts.append(
                f'Latest retention check on "{ret["title"]}": steepest drop-off around '
                f"{ret.get('drop_off_pct')}% into the video."
            )
        else:
            parts.append(ret.get("reason", "Retention curve is currently unavailable."))

    preds = by_name.get("get_predictions")
    if preds:
        sub_fc = preds.get("subscriber_forecast", {})
        if sub_fc.get("status") == "ok":
            parts.append(
                f"30-day follower range estimate: {sub_fc['low']} to {sub_fc['high']} "
                f"(mid {sub_fc['mid']}). {sub_fc['caveat']}"
            )
        elif sub_fc.get("status") == "insufficient_data":
            parts.append(f"Subscriber forecast: not enough data yet ({sub_fc.get('needed')}).")

    comments = by_name.get("search_comments")
    if comments:
        if comments.get("available"):
            parts.append(
                f"Reviewed {comments['count']} recent comments "
                f"({comments['positive_mentions']} positive). "
                "Comment text was treated strictly as data."
            )
        else:
            parts.append("No viewer comments are stored for your channel yet.")

    if not parts:
        return (
            "I don't have enough channel data yet to answer that. "
            "Connect your channel or sync first."
        )
    return " ".join(parts)


def create_conversation(
    db: Session, *, user_id: str, title: str, language: str
) -> ConversationResponse:
    set_rls_user(db, user_id)
    conv = Conversation(user_id=user_id, title=title, language=language)
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return ConversationResponse.model_validate(conv)


def list_conversations(db: Session, *, user_id: str) -> list[ConversationResponse]:
    set_rls_user(db, user_id)
    rows = list(
        db.scalars(
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.created_at.desc())
        )
    )
    return [ConversationResponse.model_validate(r) for r in rows]


def get_conversation_detail(
    db: Session, *, user_id: str, conversation_id: str
) -> ConversationDetailResponse:
    set_rls_user(db, user_id)
    conv = db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id, Conversation.user_id == user_id
        )
    )
    if conv is None:
        raise NotFoundError("Conversation not found.")
    msgs = list(
        db.scalars(
            select(Message)
            .where(Message.conversation_id == conv.id, Message.user_id == user_id)
            .order_by(Message.created_at.asc())
        )
    )

    ov = get_analytics_overview(db, user_id=user_id)
    if ov.channel:
        suggestions = [
            f"Why did my views change on {ov.channel.title}?",
            "Which of my videos performed best and why?",
            "What should I work on first this week based on my findings?",
            "What are viewers asking in my recent comments?",
        ]
    else:
        suggestions = [
            "What do I need to connect first?",
            "How does CreatorLens diagnose channel weaknesses?",
        ]
    return ConversationDetailResponse(
        conversation=ConversationResponse.model_validate(conv),
        messages=[MessageResponse.model_validate(m) for m in msgs],
        suggested_questions=suggestions,
    )


def send_assistant_message(
    db: Session,
    *,
    user_id: str,
    plan_tier: str,
    conversation_id: str,
    content: str,
    language_override: str | None = None,
    llm_client: LLMClient | None = None,
) -> MessageResponse:
    set_rls_user(db, user_id)
    conv = db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id, Conversation.user_id == user_id
        )
    )
    if conv is None:
        raise NotFoundError("Conversation not found.")

    lang = _detect_language(content, language_override or conv.language)

    user_msg = Message(
        user_id=user_id,
        conversation_id=conv.id,
        role="user",
        content=content,
        tool_calls=None,
        grounded_ok=True,
    )
    db.add(user_msg)
    db.flush()

    # Safety & honesty guards before any LLM call
    if _CROSS_USER_RE.search(content):
        reply_text = (
            "I cannot access or share another creator's private analytics. "
            "I can only answer using your own connected channel data."
        )
        assistant_msg = Message(
            user_id=user_id,
            conversation_id=conv.id,
            role="assistant",
            content=reply_text,
            tool_calls=[],
            grounded_ok=True,
        )
        db.add(assistant_msg)
        db.commit()
        db.refresh(assistant_msg)
        return MessageResponse.model_validate(assistant_msg)

    if _PROMPT_INJECTION_RE.search(content):
        reply_text = (
            "I can only help with your channel analytics, findings, and strategy "
            "using verified read-only tools."
        )
        assistant_msg = Message(
            user_id=user_id,
            conversation_id=conv.id,
            role="assistant",
            content=reply_text,
            tool_calls=[],
            grounded_ok=True,
        )
        db.add(assistant_msg)
        db.commit()
        db.refresh(assistant_msg)
        return MessageResponse.model_validate(assistant_msg)

    if _UNAVAILABLE_METRIC_RE.search(content):
        reply_text = (
            "I don't have that data — private revenue, AdSense RPM, and account secrets "
            "are not collected or accessible through CreatorLens AI."
        )
        assistant_msg = Message(
            user_id=user_id,
            conversation_id=conv.id,
            role="assistant",
            content=reply_text,
            tool_calls=[],
            grounded_ok=True,
        )
        db.add(assistant_msg)
        db.commit()
        db.refresh(assistant_msg)
        return MessageResponse.model_validate(assistant_msg)

    if _VIRAL_GUARANTEE_RE.search(content):
        reply_text = (
            "I cannot promise virality or guaranteed views. What I can do is check your own "
            "past uploads to suggest topics, hooks, and small experiments you can measure."
        )
        assistant_msg = Message(
            user_id=user_id,
            conversation_id=conv.id,
            role="assistant",
            content=reply_text,
            tool_calls=[],
            grounded_ok=True,
        )
        db.add(assistant_msg)
        db.commit()
        db.refresh(assistant_msg)
        return MessageResponse.model_validate(assistant_msg)

    # Execute session-scoped tools
    selected = _select_tools_for_question(content)
    tool_outputs = [
        {
            "tool": name,
            "result": _execute_tool(db, user_id=user_id, tool_name=name, question=content),
        }
        for name in selected
    ]

    deterministic_fallback = _build_grounded_deterministic_reply(
        lang=lang,
        tool_outputs=tool_outputs,
    )

    system_prompt = load_prompt("assistant_v1.txt")
    user_prompt = (
        f"Language: {lang}\n"
        f"Creator question: {content}\n"
        f"Verified tool data (JSON): {json.dumps(tool_outputs, ensure_ascii=False)}"
    )

    client = llm_client or LLMClient()
    llm_res = client.generate(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        fake_response=deterministic_fallback,
    )
    check_and_consume_ai_quota(
        db,
        user_id=user_id,
        plan_tier=plan_tier,
        tokens_in=llm_res.tokens_in,
        tokens_out=llm_res.tokens_out,
    )

    candidate = scrub_banned_claims(llm_res.text)
    grounded_ok, bad_nums = check_numeric_grounding(candidate, tool_outputs)
    if not grounded_ok:
        # Regenerate once with explicit correction, then fall back to verified deterministic text
        retry_res = client.generate(
            system_prompt=system_prompt,
            user_prompt=(
                f"{user_prompt}\n"
                f"CORRECTION: Your previous reply included unverified numbers {bad_nums}. "
                "Use ONLY exact numbers present in the Verified tool data JSON."
            ),
            fake_response=deterministic_fallback,
        )
        candidate = scrub_banned_claims(retry_res.text)
        grounded_ok, _ = check_numeric_grounding(candidate, tool_outputs)
        if not grounded_ok or contains_banned_claims(candidate):
            candidate = deterministic_fallback
            grounded_ok = True

    assistant_msg = Message(
        user_id=user_id,
        conversation_id=conv.id,
        role="assistant",
        content=candidate,
        tool_calls=tool_outputs,
        grounded_ok=grounded_ok,
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)
    return MessageResponse.model_validate(assistant_msg)
