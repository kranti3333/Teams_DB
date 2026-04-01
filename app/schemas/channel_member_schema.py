from pydantic import BaseModel
from uuid import UUID
from app.core.constants import SYSTEM_ROLES


class ChannelMemberAdd(BaseModel):

    user_id: UUID
    role: str

    @classmethod
    def validate_role(cls, role):
        if role not in SYSTEM_ROLES:
            raise ValueError("Invalid role")
        return role


class ChannelMemberResponse(BaseModel):

    id: UUID
    channel_id: UUID
    user_id: UUID
    role: str
    status: str

    class Config:
        from_attributes = True