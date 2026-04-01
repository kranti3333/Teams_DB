import uuid
from sqlalchemy import Column, ForeignKey
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class BreakoutParticipant(Base):

    __tablename__ = "breakout_participants"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    room_id = Column(UUID(as_uuid=True), ForeignKey("breakout_rooms.id"))

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))