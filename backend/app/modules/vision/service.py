"""Thumbnail measurement & readability analysis with secure image re-encoding (H-10, H-11, S-11)."""

from __future__ import annotations

from io import BytesIO
from typing import Any

import numpy as np
from fastapi import APIRouter, Depends, File, UploadFile
from PIL import Image, UnidentifiedImageError
from sqlalchemy.orm import Session

from app.core.db import get_db, set_rls_user
from app.core.errors import AppError
from app.modules.auth.deps import get_current_user
from app.modules.auth.models import User
from app.modules.diagnosis.models import ThumbnailFeature
from app.modules.reports.storage import save_bytes

vision_router = APIRouter(prefix="/thumbnails", tags=["thumbnails"])

MAX_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


def analyse_thumbnail_bytes(
    db: Session,
    *,
    user_id: str,
    filename: str,
    raw_bytes: bytes,
) -> dict[str, Any]:
    """Validate, re-encode (strip EXIF/payloads), and measure visual attributes of a thumbnail."""
    ext = ("." + filename.rsplit(".", 1)[-1].lower()) if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise AppError(
            "Only PNG, JPG, JPEG, and WEBP images are supported.",
            status_code=422,
            error_code="invalid_image_type",
        )
    if len(raw_bytes) == 0 or len(raw_bytes) > MAX_IMAGE_BYTES:
        raise AppError(
            "Image size must be between 1 byte and 5 MB.",
            status_code=422,
            error_code="invalid_file_size",
        )

    try:
        with Image.open(BytesIO(raw_bytes)) as img:
            img.verify()
        with Image.open(BytesIO(raw_bytes)) as clean_img:
            rgb = clean_img.convert("RGB")
            width, height = rgb.size
            # Re-encode cleanly into PNG bytes to strip metadata/EXIF
            out_buf = BytesIO()
            rgb.save(out_buf, format="PNG")
            reencoded_bytes = out_buf.getvalue()
            arr = np.asarray(rgb.resize((320, 180)), dtype=float)
    except (UnidentifiedImageError, OSError) as exc:
        raise AppError(
            "Uploaded file is not a valid readable image.",
            status_code=422,
            error_code="invalid_image_content",
        ) from exc

    # Luminance & RMS contrast
    lum = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
    brightness = round(float(np.mean(lum)) / 255.0, 3)
    contrast = round(float(np.std(lum)) / 128.0, 3)

    # Clutter proxy via spatial gradient density
    gx = np.abs(np.diff(lum, axis=1))
    gy = np.abs(np.diff(lum, axis=0))
    edge_density = float((np.mean(gx > 25.0) + np.mean(gy > 25.0)) / 2.0)
    clutter_score = round(min(1.0, edge_density * 2.5), 3)

    # Text readability proxy: high local contrast regions in center/left bands
    text_readability = "good" if contrast >= 0.35 and clutter_score < 0.65 else "needs_contrast"

    # Simple skin-tone presence heuristic in YCbCr-like bounds (for face/person presence check)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    skin_mask = (r > 95) & (g > 40) & (b > 20) & ((r - g) > 15) & (r > b)
    face_present_est = bool(np.mean(skin_mask) >= 0.04)

    # Dominant average color hex
    avg_rgb = np.mean(arr.reshape(-1, 3), axis=0).astype(int)
    dominant_hex = f"#{avg_rgb[0]:02x}{avg_rgb[1]:02x}{avg_rgb[2]:02x}"

    tips: list[str] = []
    if width < 1280 or height < 720:
        tips.append("Upload at least 1280x720 px so thumbnails stay sharp on TV and desktop.")
    if brightness < 0.25:
        tips.append("Image is dark; brighten the subject so it stands out in feeds.")
    if contrast < 0.30:
        tips.append("Low contrast detected; separate foreground text/subject from the background.")
    if clutter_score >= 0.65:
        tips.append("High visual clutter; simplify background elements for 360 px mobile screens.")
    if not tips:
        tips.append("Resolution, brightness, and contrast look balanced for mobile feeds.")

    features = {
        "width": width,
        "height": height,
        "brightness": brightness,
        "contrast": contrast,
        "clutter_score": clutter_score,
        "text_readability": text_readability,
        "face_present_est": face_present_est,
        "dominant_color": dominant_hex,
        "suggestions": tips,
        "note": (
            "These are image measurements and readability tips only; thumbnail features "
            "do not predict popularity or views."
        ),
    }

    set_rls_user(db, user_id)
    rel_key = save_bytes(f"thumbnails/{user_id}/{filename.rsplit('.', 1)[0]}.png", reencoded_bytes)
    row = ThumbnailFeature(user_id=user_id, image_ref=rel_key, features=features)
    db.add(row)
    db.commit()
    return {"id": row.id, **features}


@vision_router.post("/analyse")
async def analyse_thumbnail(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    raw_bytes = await file.read()
    return analyse_thumbnail_bytes(
        db,
        user_id=user.id,
        filename=file.filename or "thumb.png",
        raw_bytes=raw_bytes,
    )
