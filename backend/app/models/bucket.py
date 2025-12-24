from datetime import datetime
from sqlalchemy import String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Bucket(Base):
    __tablename__ = "buckets"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))  # NULL for system defaults
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    user: Mapped["User | None"] = relationship(back_populates="buckets")
    classifications: Mapped[list["Classification"]] = relationship(back_populates="bucket")
    settings: Mapped[list["BucketSetting"]] = relationship(back_populates="bucket")


class BucketSetting(Base):
    __tablename__ = "bucket_settings"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    bucket_id: Mapped[int] = mapped_column(ForeignKey("buckets.id"), primary_key=True)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    user: Mapped["User"] = relationship(back_populates="bucket_settings")
    bucket: Mapped["Bucket"] = relationship(back_populates="settings")
