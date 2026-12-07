"""Registry of all SQLAlchemy models for Alembic autogenerate and metadata creation."""

from app.modules.analytics.models import (
    Channel,
    ChannelSnapshot,
    ContentEmbedding,
    ContentItem,
    ContentSnapshot,
    PublicComment,
    RetentionCurve,
)
from app.modules.auth.models import AuditLog, EmailToken, SessionRecord, User, UserProfile
from app.modules.diagnosis.models import (
    AIUsage,
    Conversation,
    Finding,
    Message,
    ModelVersion,
    Prediction,
    ThumbnailFeature,
)
from app.modules.integrations.models import ConnectedAccount, OAuthToken
from app.modules.privacy.models import Consent
from app.modules.tracking.models import (
    BenchmarkGroup,
    CalendarItem,
    Experiment,
    ExperimentObservation,
    Goal,
    LearningPlan,
    LearningTask,
    Recommendation,
    RecommendationOutcome,
    Report,
)

__all__ = [
    "AIUsage",
    "AuditLog",
    "BenchmarkGroup",
    "CalendarItem",
    "Channel",
    "ChannelSnapshot",
    "ConnectedAccount",
    "Consent",
    "ContentEmbedding",
    "ContentItem",
    "ContentSnapshot",
    "Conversation",
    "EmailToken",
    "Experiment",
    "ExperimentObservation",
    "Finding",
    "Goal",
    "LearningPlan",
    "LearningTask",
    "Message",
    "ModelVersion",
    "OAuthToken",
    "Prediction",
    "PublicComment",
    "Recommendation",
    "RecommendationOutcome",
    "Report",
    "RetentionCurve",
    "SessionRecord",
    "ThumbnailFeature",
    "User",
    "UserProfile",
]
