import uuid
from sqlalchemy import Column, String, ForeignKey
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class BreakoutRoom(Base):

    __tablename__ = "breakout_rooms"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    meeting_id = Column(UUID(as_uuid=True), ForeignKey("meetings.id"))

    name = Column(String)