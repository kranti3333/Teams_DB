from sqlalchemy import Column, String, Date
from sqlalchemy.dialects.postgresql import UUID
from uuid import uuid4
from app.models.base import Base


class Standup(Base):

    __tablename__ = "standups"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID)
    yesterday = Column(String)
    today = Column(String)
    blockers = Column(String)
    date = Column(Date)