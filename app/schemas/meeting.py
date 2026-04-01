from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import uuid


class MeetingCreate(BaseModel):

    title: str

    meeting_type: str

    channel_id: Optional[uuid.UUID]

    scheduled_at: Optional[datetime]


class MeetingResponse(BaseModel):

    id: uuid.UUID

    title: str

    host_id: uuid.UUID

    meeting_type: str

class MeetingSettingsUpdate(BaseModel):

    audio_settings: Optional[str]

    language: Optional[str]

    video_effects: Optional[str]


class ViewChange(BaseModel):

    view_mode: str