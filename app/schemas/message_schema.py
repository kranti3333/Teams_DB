from pydantic import BaseModel
from uuid import UUID
from typing import Optional, List, Dict
from datetime import datetime


class MessageMetadata(BaseModel):

    mentions: Optional[List[UUID]] = []
    links: Optional[List[Dict]] = []
    emojis: Optional[Dict] = {}
    hashtags: Optional[List[str]] = []
    custom_data: Optional[Dict] = {}


class MessageCreate(BaseModel):

    content: str
    content_type: Optional[str] = "text"

    metadata: Optional[MessageMetadata] = {}

    parent_id: Optional[UUID] = None
    root_id: Optional[UUID] = None

    reply_to_message_id: Optional[UUID] = None

    is_pinned: Optional[bool] = False
    is_private: Optional[bool] = False


class MessageUpdate(BaseModel):

    content: str
class MessageResponse(BaseModel):

    id: UUID
    channel_id: UUID
    user_id: UUID

    parent_id: Optional[UUID]
    root_id: Optional[UUID]

    thread_count: int

    content: str
    content_type: str

    metadata_: Dict

    is_pinned: bool
    is_edited: bool
    is_deleted: bool

    deleted_by: Optional[UUID]

    is_system_message: bool
    is_bot_message: bool
    is_private: bool

    forward_from_message_id: Optional[UUID]
    forward_from_channel_id: Optional[UUID]

    reply_to_message_id: Optional[UUID]

    edit_history: List[Dict]

    created_at: datetime
    updated_at: datetime

    pinned_at: Optional[datetime]
    deleted_at: Optional[datetime]
    last_reply_at: Optional[datetime]

    class Config:
        from_attributes = True