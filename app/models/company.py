import uuid
from sqlalchemy import String, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String, unique=True)
    domain: Mapped[str] = mapped_column(String, unique=True)

    # Domain verification
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    verification_token: Mapped[str | None] = mapped_column(String, nullable=True)

    # Auth Policies
    sso_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    mfa_required: Mapped[bool] = mapped_column(Boolean, default=True)
    max_sessions: Mapped[int] = mapped_column(default=3)
    sso_provider: Mapped[str | None] = mapped_column(nullable=True)
    sso_client_id: Mapped[str | None] = mapped_column(nullable=True)
    sso_client_secret: Mapped[str | None] = mapped_column(nullable=True)
    sso_authorize_url: Mapped[str | None] = mapped_column(nullable=True)
    sso_token_url: Mapped[str | None] = mapped_column(nullable=True)
    sso_jwks_url: Mapped[str | None] = mapped_column(nullable=True)
    sso_redirect_uri: Mapped[str | None] = mapped_column(nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    users = relationship("User", back_populates="company")