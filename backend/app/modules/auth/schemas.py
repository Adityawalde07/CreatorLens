"""Pydantic schemas for authentication, sessions, 2FA, profile, and consents."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    display_name: str = Field(default="Creator", min_length=1, max_length=120)


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=8, max_length=256)


class ResendVerificationRequest(BaseModel):
    email: EmailStr


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    totp_code: str | None = Field(default=None, max_length=16)
    recovery_code: str | None = Field(default=None, max_length=32)


class RefreshRequest(BaseModel):
    refresh_token: str | None = None


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=8, max_length=256)
    new_password: str = Field(min_length=1, max_length=128)


class TwoFactorVerifyRequest(BaseModel):
    code: str = Field(min_length=6, max_length=8)


class TwoFactorDisableRequest(BaseModel):
    password: str = Field(min_length=1, max_length=128)
    code: str = Field(min_length=6, max_length=8)


class UserSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    email_verified_at: datetime | None
    totp_enabled: bool
    plan_tier: str
    status: str
    created_at: datetime


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    display_name: str
    niche: str | None
    audience_size_band: str | None
    goals: list[str] | None
    problems: list[str] | None
    language: str
    timezone: str
    onboarding_completed: bool


class ProfileUpdateRequest(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    niche: str | None = Field(default=None, max_length=120)
    audience_size_band: str | None = Field(default=None, max_length=64)
    goals: list[str] | None = Field(default=None, max_length=10)
    problems: list[str] | None = Field(default=None, max_length=10)
    language: str | None = Field(default=None, pattern="^(en|hi|mr|hinglish)$")
    timezone: str | None = Field(default=None, max_length=64)
    onboarding_completed: bool | None = None


class MeResponse(BaseModel):
    user: UserSummary
    profile: ProfileResponse


class RegisterResponse(BaseModel):
    user: UserSummary
    message: str


class AuthResponse(BaseModel):
    user: UserSummary
    access_token: str
    csrf_token: str
    token_type: str = "bearer"  # noqa: S105


class MessageResponse(BaseModel):
    message: str


class TwoFactorSetupResponse(BaseModel):
    otpauth_uri: str
    qr_data_url: str
    recovery_codes: list[str]


class SessionSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_agent: str | None
    created_at: datetime
    expires_at: datetime
    revoked_at: datetime | None
    is_current: bool = False


class ConsentItem(BaseModel):
    type: str = Field(min_length=1, max_length=64)
    granted: bool
    version: str = Field(default="v1.0", max_length=32)


class ConsentRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    type: str
    granted: bool
    version: str
    at: datetime


class ConsentsUpdateRequest(BaseModel):
    consents: list[ConsentItem]
