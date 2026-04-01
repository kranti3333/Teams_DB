from pydantic import BaseModel
from typing import Optional


class PresenceUpdate(BaseModel):

    status: str
    custom_status_text: Optional[str] = None
    custom_status_emoji: Optional[str] = None


class CustomStatus(BaseModel):

    text: Optional[str] = None
    emoji: Optional[str] = None