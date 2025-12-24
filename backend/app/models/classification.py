from datetime import datetime
from sqlalchemy import String, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Classification(Base):
    __tablename__ = "classifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    thread_id: Mapped[str] = mapped_column(String(255), nullable=False)
    bucket_id: Mapped[int] = mapped_column(ForeignKey("buckets.id"), nullable=False)
    classified_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("user_id", "thread_id", name="uq_user_thread"),
    )

    # Relationships
    user: Mapped["User"] = relationship(back_populates="classifications")
    bucket: Mapped["Bucket"] = relationship(back_populates="classifications")
