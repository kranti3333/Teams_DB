from pydantic import BaseModel
from uuid import UUID


class BookmarkCreate(BaseModel):

    message_id: UUID


class BookmarkResponse(BaseModel):

    id: UUID
    user_id: UUID
    message_id: UUID

    class Config:
        from_attributes = True