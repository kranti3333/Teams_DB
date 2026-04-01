import uuid
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from app.models.base import Base


class Meeting(Base):

    __tablename__ = "meetings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id"), nullable=False)

    created_by  = Column(UUID(as_uuid=True), ForeignKey("users.id"))

    title = Column(String)

    meeting_type = Column(String, default="instant")
    channel_id = Column(UUID(as_uuid=True), ForeignKey("channels.id"))
    scheduled_at = Column(DateTime(timezone=True))

    is_locked = Column(Boolean, default=False)

    waiting_room_enabled = Column(Boolean, default=True)

    is_recording = Column(Boolean, default=False)

    started_at = Column(DateTime(timezone=True), server_default=func.now())

    ended_at = Column(DateTime(timezone=True))

    audio_settings = Column(String)
    language = Column(String)
    video_effects = Column(String)

    created_at = Column(DateTime(timezone=True), server_default=func.now())