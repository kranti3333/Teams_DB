from sqlalchemy import Column, String, Float
from sqlalchemy.dialects.postgresql import UUID
from uuid import uuid4
from app.models.base import Base


class Expense(Base):

    __tablename__ = "expenses"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID)
    amount = Column(Float)
    description = Column(String)
    status = Column(String, default="pending")