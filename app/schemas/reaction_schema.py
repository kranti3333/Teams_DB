from pydantic import BaseModel
from uuid import UUID


class ReactionCreate(BaseModel):

    emoji: str


class ReactionResponse(BaseModel):

    id: UUID
    message_id: UUID
    user_id: UUID
    emoji: str

    class Config:
        from_attributes = True