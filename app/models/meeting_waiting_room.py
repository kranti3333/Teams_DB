import uuid
from sqlalchemy import Column, ForeignKey, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

from app.models.base import Base


class MeetingWaitingRoom(Base):

    __tablename__ = "meeting_waiting_room"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    meeting_id = Column(UUID(as_uuid=True), ForeignKey("meetings.id"))

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))

    requested_at = Column(DateTime(timezone=True), server_default=func.now())