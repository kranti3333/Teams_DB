from pydantic import BaseModel
from uuid import UUID


class AttachmentCreate(BaseModel):

    file_name: str
    file_type: str
    file_url: str


class AttachmentResponse(BaseModel):

    id: UUID
    message_id: UUID
    file_name: str
    file_type: str
    file_url: str

    class Config:
        from_attributes = True