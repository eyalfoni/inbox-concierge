from datetime import datetime
from sqlalchemy import String, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    name: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_login: Mapped[datetime | None] = mapped_column(DateTime)

    # Relationships
    oauth_token: Mapped["OAuthToken"] = relationship(back_populates="user", uselist=False)
    buckets: Mapped[list["Bucket"]] = relationship(back_populates="user")
    bucket_settings: Mapped[list["BucketSetting"]] = relationship(back_populates="user")
    classifications: Mapped[list["Classification"]] = relationship(back_populates="user")
    email_cache: Mapped[list["EmailCache"]] = relationship(back_populates="user")
