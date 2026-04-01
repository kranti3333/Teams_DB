import uuid
from datetime import datetime

from sqlalchemy import String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class UserPresence(Base):

    __tablename__ = "user_presence"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id")
    )

    status: Mapped[str] = mapped_column(String, default="offline")

    custom_status_text: Mapped[str | None] = mapped_column(String, nullable=True)
    custom_status_emoji: Mapped[str | None] = mapped_column(String, nullable=True)

    last_seen: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)