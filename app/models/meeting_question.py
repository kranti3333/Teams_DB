import uuid
from sqlalchemy import Boolean, Column, Integer, String, ForeignKey
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class MeetingQuestion(Base):

    __tablename__ = "meeting_questions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    meeting_id = Column(UUID(as_uuid=True), ForeignKey("meetings.id"))

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))

    question = Column(String)

    answer = Column(String)

    upvotes = Column(Integer, default=0)

    is_pinned = Column(Boolean, default=False)