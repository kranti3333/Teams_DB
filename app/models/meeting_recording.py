import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from app.models.base import Base


class MeetingRecording(Base):

    __tablename__ = "meeting_recordings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    meeting_id = Column(UUID(as_uuid=True), ForeignKey("meetings.id"))

    file_url = Column(String)
    duration = Column(String)

    created_at = Column(DateTime(timezone=True), server_default=func.now())