from pydantic import BaseModel
from uuid import UUID


class MessageReadResponse(BaseModel):

    id: UUID
    message_id: UUID
    user_id: UUID

    class Config:
        from_attributes = True