import uuid
from sqlalchemy import Column, String, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class MeetingPollOption(Base):

    __tablename__ = "meeting_poll_options"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    poll_id = Column(UUID(as_uuid=True), ForeignKey("meeting_polls.id"))

    option_text = Column(String)

    votes = Column(Integer, default=0)