import uuid
from sqlalchemy import Column, Boolean, DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from app.models.base import Base


class MeetingParticipant(Base):

    __tablename__ = "meeting_participants"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    meeting_id = Column(UUID(as_uuid=True), ForeignKey("meetings.id"))

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))

    role = Column(String, default="participant")

    is_muted = Column(Boolean, default=False)

    video_enabled = Column(Boolean, default=True)

    hand_raised = Column(Boolean, default=False)

    joined_at = Column(DateTime(timezone=True), server_default=func.now())

    left_at = Column(DateTime(timezone=True))