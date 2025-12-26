from datetime import datetime
from sqlalchemy.orm import Session

from app.models import Classification
from app.repositories.base import BaseRepository


class ClassificationRepository(BaseRepository[Classification]):
    """Repository for Classification model operations."""

    def __init__(self, db: Session):
        super().__init__(Classification, db)

    def get_thread_ids_for_user(self, user_id: int) -> set[str]:
        """Get set of thread IDs that have been classified for a user."""
        rows = self.db.query(Classification.thread_id).filter(
            Classification.user_id == user_id
        ).all()
        return {row[0] for row in rows}

    def get_thread_bucket_map(self, user_id: int, thread_ids: list[str]) -> dict[str, int]:
        """Get mapping of thread_id -> bucket_id for given threads."""
        if not thread_ids:
            return {}
        classifications = self.db.query(Classification).filter(
            Classification.user_id == user_id,
            Classification.thread_id.in_(thread_ids),
        ).all()
        return {c.thread_id: c.bucket_id for c in classifications}

    def get_thread_ids_for_bucket(self, user_id: int, bucket_id: int):
        """Get subquery of thread IDs classified into a specific bucket."""
        return self.db.query(Classification.thread_id).filter(
            Classification.user_id == user_id,
            Classification.bucket_id == bucket_id,
        ).subquery()

    def delete_for_user(self, user_id: int) -> int:
        """Delete all classifications for a user. Returns count of deleted rows."""
        return self.db.query(Classification).filter(
            Classification.user_id == user_id
        ).delete()

    def delete_for_bucket(self, bucket_id: int) -> int:
        """Delete all classifications for a bucket. Returns count of deleted rows."""
        return self.db.query(Classification).filter(
            Classification.bucket_id == bucket_id
        ).delete()

    def bulk_create(
        self,
        user_id: int,
        classifications_data: list[tuple[str, int]],  # list of (thread_id, bucket_id)
    ) -> list[Classification]:
        """Bulk create classifications."""
        classifications = [
            Classification(
                user_id=user_id,
                thread_id=thread_id,
                bucket_id=bucket_id,
                classified_at=datetime.utcnow(),
            )
            for thread_id, bucket_id in classifications_data
        ]
        self.db.add_all(classifications)
        return classifications
