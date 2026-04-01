import uuid
from datetime import datetime
from sqlalchemy import String, Boolean, ForeignKey, Integer, JSON, DateTime, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base


class Message(Base):

    __tablename__ = "messages"

    # ------------------------------------------------
    # PRIMARY KEY
    # ------------------------------------------------
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    # ------------------------------------------------
    # RELATIONS
    # ------------------------------------------------
    channel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("channels.id"),
        index=True
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        index=True
    )

    # ------------------------------------------------
    # THREAD STRUCTURE
    # ------------------------------------------------
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
        index=True
    )

    root_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
        index=True
    )

    thread_count: Mapped[int] = mapped_column(
        Integer,
        default=0
    )

    # ------------------------------------------------
    # MESSAGE CONTENT
    # ------------------------------------------------
    content: Mapped[str] = mapped_column(String)

    content_type: Mapped[str] = mapped_column(
        String,
        default="text"
    )

    # metadata for mentions, emojis, hashtags, links
    metadata_: Mapped[dict] = mapped_column(
        JSON,
        default=dict
    )

    # ------------------------------------------------
    # MESSAGE FLAGS
    # ------------------------------------------------
    is_pinned: Mapped[bool] = mapped_column(Boolean, default=False)
    is_edited: Mapped[bool] = mapped_column(Boolean, default=False)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)

    deleted_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True
    )

    is_system_message: Mapped[bool] = mapped_column(Boolean, default=False)
    is_bot_message: Mapped[bool] = mapped_column(Boolean, default=False)
    is_private: Mapped[bool] = mapped_column(Boolean, default=False)

    # ------------------------------------------------
    # FORWARDING
    # ------------------------------------------------
    forward_from_message_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True
    )

    forward_from_channel_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True
    )

    # ------------------------------------------------
    # REPLY
    # ------------------------------------------------
    reply_to_message_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True
    )

    # edit history storage
    edit_history: Mapped[list] = mapped_column(
        JSON,
        default=list
    )

    # ------------------------------------------------
    # TIMESTAMPS
    # ------------------------------------------------
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        index=True
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    pinned_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_reply_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # ------------------------------------------------
    # RELATIONSHIPS
    # ------------------------------------------------
    channel = relationship("Channel", back_populates="messages")
    sender = relationship("User")


# ------------------------------------------------
# INDEXES (VERY IMPORTANT FOR CHAT SYSTEM)
# ------------------------------------------------
Index("idx_message_channel_created", Message.channel_id, Message.created_at)
Index("idx_message_thread_root", Message.root_id)

