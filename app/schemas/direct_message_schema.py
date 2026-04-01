from pydantic import BaseModel
from uuid import UUID
from typing import Optional


class DirectMessageCreate(BaseModel):

    content: str
    content_type: Optional[str] = "text"