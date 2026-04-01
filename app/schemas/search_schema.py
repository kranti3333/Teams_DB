from pydantic import BaseModel
from typing import Optional


class SearchQuery(BaseModel):

    query: str
    limit: Optional[int] = 20
    offset: Optional[int] = 0