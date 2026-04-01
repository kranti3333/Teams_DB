import uuid
from sqlalchemy import Column, Integer, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

from app.models.base import Base


class MeetingAnalytics(Base):

    __tablename__ = "meeting_analytics"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    meeting_id = Column(UUID(as_uuid=True))

    total_participants = Column(Integer)

    reactions_count = Column(Integer)

    screen_share_seconds = Column(Integer)

    created_at = Column(DateTime(timezone=True), server_default=func.now())