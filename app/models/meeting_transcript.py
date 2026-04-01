from sqlalchemy import Column, String, DateTime, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
import uuid

from app.models.base import Base


class MeetingTranscript(Base):

    __tablename__ = "meeting_transcripts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    meeting_id = Column(UUID(as_uuid=True), nullable=False)

    speaker_id = Column(UUID(as_uuid=True), nullable=True)

    text = Column(Text, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())