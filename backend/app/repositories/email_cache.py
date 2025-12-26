from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session

from app.models import EmailCache
from app.repositories.base import BaseRepository


class EmailCacheRepository(BaseRepository[EmailCache]):
    """Repository for EmailCache model operations."""

    def __init__(self, db: Session):
        super().__init__(EmailCache, db)

    def get_for_user(self, user_id: int) -> list[EmailCache]:
        """Get all cached emails for a user, ordered by received date."""
        return self.db.query(EmailCache).filter(
            EmailCache.user_id == user_id
        ).order_by(EmailCache.received_at.desc()).all()

    def get_most_recent(self, user_id: int) -> Optional[EmailCache]:
        """Get the most recently received cached email for a user."""
        return self.db.query(EmailCache).filter(
            EmailCache.user_id == user_id
        ).order_by(EmailCache.received_at.desc()).first()

    def get_thread_ids(self, user_id: int) -> set[str]:
        """Get set of thread IDs already cached for a user."""
        rows = self.db.query(EmailCache.thread_id).filter(
            EmailCache.user_id == user_id
        ).all()
        return {row[0] for row in rows}

    def get_unclassified(
        self,
        user_id: int,
        classified_thread_ids: set[str],
    ) -> list[EmailCache]:
        """Get emails that haven't been classified yet."""
        query = self.db.query(EmailCache).filter(EmailCache.user_id == user_id)
        if classified_thread_ids:
            query = query.filter(~EmailCache.thread_id.in_(classified_thread_ids))
        return query.all()

    def get_for_bucket(self, user_id: int, thread_ids_subquery) -> list[EmailCache]:
        """Get emails filtered by a subquery of thread IDs."""
        return self.db.query(EmailCache).filter(
            EmailCache.user_id == user_id,
            EmailCache.thread_id.in_(thread_ids_subquery),
        ).order_by(EmailCache.received_at.desc()).all()

    def create_from_metadata(
        self,
        user_id: int,
        thread_id: str,
        subject: Optional[str],
        snippet: Optional[str],
        sender_email: Optional[str],
        sender_name: Optional[str],
        received_at: Optional[datetime],
    ) -> EmailCache:
        """Create a new email cache entry."""
        email_cache = EmailCache(
            user_id=user_id,
            thread_id=thread_id,
            subject=subject,
            snippet=snippet,
            sender_email=sender_email,
            sender_name=sender_name,
            received_at=received_at,
        )
        self.db.add(email_cache)
        return email_cache
