from sqlalchemy import Column, String, DateTime, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
import uuid

from app.models.base import Base


class MeetingTask(Base):

    __tablename__ = "meeting_tasks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    meeting_id = Column(UUID(as_uuid=True), nullable=False)

    assigned_to = Column(UUID(as_uuid=True), nullable=True)

    task = Column(Text, nullable=False)

    status = Column(String, default="pending")

    created_at = Column(DateTime(timezone=True), server_default=func.now())