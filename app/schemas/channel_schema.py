from pydantic import BaseModel
from uuid import UUID
from typing import Optional, Dict
from datetime import datetime


class ChannelSettings(BaseModel):

    notifications_default: str = "all"
    allow_mentions: bool = True
    allow_file_uploads: bool = True
    allow_link_previews: bool = True
    allow_bots: bool = True
    allow_guest_access: bool = False
    moderation_settings: Dict = {}


class ChannelCreate(BaseModel):

    name: str
    slug: str
    type: str

    description: Optional[str] = None

    organization_id: UUID
    team_id: Optional[UUID] = None
    is_private: bool = False


    avatar_url: Optional[str] = None
    banner_url: Optional[str] = None

    topic: Optional[str] = None
    purpose: Optional[str] = None

    parent_channel_id: Optional[UUID] = None

    is_discoverable: bool = True
    message_retention_days: int = 365
    max_members: int = 0

    default_access: str = "member"

    settings: Optional[ChannelSettings] = None
    moderation_settings: Optional[Dict] = None


class ChannelUpdate(BaseModel):

    name: Optional[str] = None
    slug: Optional[str] = None
    description: Optional[str] = None
    is_private: Optional[bool] = None

    avatar_url: Optional[str] = None
    banner_url: Optional[str] = None

    topic: Optional[str] = None
    purpose: Optional[str] = None

    is_archived: Optional[bool] = None
    is_frozen: Optional[bool] = None
    is_discoverable: Optional[bool] = None

    message_retention_days: Optional[int] = None
    max_members: Optional[int] = None

    default_access: Optional[str] = None

    settings: Optional[ChannelSettings] = None
    moderation_settings: Optional[Dict] = None


class ChannelResponse(BaseModel):

    id: UUID
    name: str
    slug: str
    type: str

    description: Optional[str]

    created_by: UUID
    organization_id: UUID
    team_id: Optional[UUID]
    is_private: bool

    avatar_url: Optional[str]
    banner_url: Optional[str]

    topic: Optional[str]
    purpose: Optional[str]

    parent_channel_id: Optional[UUID]

    is_archived: bool
    is_frozen: bool
    is_discoverable: bool

    message_retention_days: int
    max_members: int
    default_access: str

    settings: Optional[Dict]
    moderation_settings: Optional[Dict]

    created_at: datetime
    updated_at: datetime
    archived_at: Optional[datetime]
    last_message_at: Optional[datetime]

    class Config:
        from_attributes = True