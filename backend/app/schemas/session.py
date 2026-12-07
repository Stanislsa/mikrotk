from datetime import datetime
from uuid import UUID

from pydantic import ConfigDict

from app.schemas.common import ApiModel


class SessionRead(ApiModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    user_id: UUID
    expires_at: datetime
    created_at: datetime
    last_activity_at: datetime
    revoked_at: datetime | None


class SessionSummary(SessionRead):
    is_current: bool
