"""Weekly/monthly PDF report builder using ReportLab + matplotlib heatmaps (H-9)."""

from __future__ import annotations

from datetime import UTC, datetime
from io import BytesIO
from typing import Any

import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.constants import PRODUCT_NAME
from app.core.db import set_rls_user
from app.core.errors import NotFoundError
from app.modules.analytics.service import get_analytics_overview, get_channel_content_items
from app.modules.diagnosis.service import list_findings_for_user
from app.modules.reports.heatmaps import posting_time_heatmap, upload_calendar_heatmap
from app.modules.reports.storage import (
    read_bytes,
    save_bytes,
    sign_download_token,
    verify_download_token,
)
from app.modules.tracking.models import Report


def generate_pdf_report(
    db: Session,
    *,
    user_id: str,
    period: str = "weekly",
) -> dict[str, Any]:
    """Generate and store a creator growth PDF report with embedded heatmaps."""
    set_rls_user(db, user_id)
    days = 7 if period == "weekly" else 28
    ov = get_analytics_overview(db, user_id=user_id, days=days)
    findings_res = list_findings_for_user(db, user_id=user_id)
    items = get_channel_content_items(db, user_id=user_id)

    df = (
        pd.DataFrame([{"published_at": i.published_at, "views": i.views} for i in items])
        if items
        else pd.DataFrame(columns=["published_at", "views"])
    )
    pt_png = posting_time_heatmap(df)
    cal_png = upload_calendar_heatmap(
        df["published_at"] if not df.empty else pd.Series(dtype="datetime64[ns]")
    )

    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4

    y = height - 2.0 * cm
    c.setFont("Helvetica-Bold", 18)
    c.drawString(2 * cm, y, f"{PRODUCT_NAME} — {period.title()} Growth Report")
    y -= 0.7 * cm

    c.setFont("Helvetica", 10)
    demo_tag = " [DEMO DATA]" if ov.is_demo else ""
    ch_title = ov.channel.title if ov.channel else "No channel connected"
    gen_str = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    c.drawString(2 * cm, y, f"Channel: {ch_title}{demo_tag} | Generated: {gen_str}")
    y -= 0.9 * cm

    c.setFont("Helvetica-Bold", 12)
    c.drawString(2 * cm, y, f"Performance Summary (Last {days} Days)")
    y -= 0.55 * cm
    c.setFont("Helvetica", 10)
    c.drawString(
        2 * cm,
        y,
        f"Views: {ov.current.views:,} | Likes: {ov.current.likes:,} | "
        f"Engagement: {ov.current.engagement_rate * 100:.1f}% | "
        f"Health Score: {findings_res.health_score.total_score}/100",
    )
    y -= 0.9 * cm

    c.setFont("Helvetica-Bold", 12)
    c.drawString(2 * cm, y, "Key Findings & Next Steps")
    y -= 0.5 * cm
    c.setFont("Helvetica", 9.5)
    for f in findings_res.findings[:4]:
        c.drawString(2 * cm, y, f"- [{f.confidence.upper()}] {f.problem[:92]}")
        y -= 0.42 * cm
        c.drawString(2.4 * cm, y, f"Next: {f.action[:90]}")
        y -= 0.52 * cm
    if not findings_res.findings:
        c.drawString(2 * cm, y, "No active weakness flags detected in this period.")
        y -= 0.6 * cm

    # Embed matplotlib heatmaps
    y -= 0.3 * cm
    c.drawImage(
        ImageReader(BytesIO(pt_png)),
        2 * cm,
        max(9.5 * cm, y - 8.2 * cm),
        width=16 * cm,
        height=8 * cm,
    )
    c.drawImage(ImageReader(BytesIO(cal_png)), 2 * cm, 2.2 * cm, width=16 * cm, height=4.2 * cm)

    c.setFont("Helvetica-Oblique", 8)
    c.drawString(
        2 * cm,
        1.2 * cm,
        "Honest analytics note: past patterns and observed changes do not guarantee future views.",
    )
    c.showPage()
    c.save()

    pdf_bytes = buf.getvalue()
    now = datetime.now(UTC)
    rel_key = f"reports/{user_id}/report_{period}_{now.strftime('%Y%m%d%H%M%S')}.pdf"
    save_bytes(rel_key, pdf_bytes)

    summary = {
        "views": ov.current.views,
        "health_score": findings_res.health_score.total_score,
        "findings_count": len(findings_res.findings),
        "is_demo": ov.is_demo,
    }
    row = Report(
        user_id=user_id,
        period=period,
        file_ref=rel_key,
        summary=summary,
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    exp, sig = sign_download_token(report_id=row.id, user_id=user_id)
    return {
        "id": row.id,
        "period": row.period,
        "summary": row.summary,
        "created_at": row.created_at,
        "download_url": f"/api/v1/reports/{row.id}/download?exp={exp}&sig={sig}",
    }


def list_reports(db: Session, *, user_id: str) -> list[dict[str, Any]]:
    set_rls_user(db, user_id)
    rows = list(
        db.scalars(
            select(Report).where(Report.user_id == user_id).order_by(Report.created_at.desc())
        )
    )
    out = []
    for r in rows:
        exp, sig = sign_download_token(report_id=r.id, user_id=user_id)
        out.append(
            {
                "id": r.id,
                "period": r.period,
                "summary": r.summary,
                "created_at": r.created_at,
                "download_url": f"/api/v1/reports/{r.id}/download?exp={exp}&sig={sig}",
            }
        )
    return out


def download_report_bytes(
    db: Session,
    *,
    user_id: str,
    report_id: str,
    exp: int | None = None,
    sig: str | None = None,
) -> bytes:
    set_rls_user(db, user_id)
    row = db.scalar(select(Report).where(Report.id == report_id, Report.user_id == user_id))
    if row is None:
        raise NotFoundError("Report not found.")
    if exp is not None and sig is not None:
        verify_download_token(report_id=report_id, user_id=user_id, exp=exp, sig=sig)
    return read_bytes(row.file_ref)
