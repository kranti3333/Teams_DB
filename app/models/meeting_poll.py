import uuid
from sqlalchemy import Boolean, Column, String, ForeignKey
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class MeetingPoll(Base):

    __tablename__ = "meeting_polls"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    meeting_id = Column(UUID(as_uuid=True), ForeignKey("meetings.id"))

    question = Column(String)
    is_closed = Column(Boolean, default=False)