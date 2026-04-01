from pydantic import BaseModel
from uuid import UUID
from datetime import datetime


class MentionResponse(BaseModel):

    id: UUID
    message_id: UUID
    mentioned_user_id: UUID
    is_read: bool
    created_at: datetime

    class Config:
        from_attributes = True