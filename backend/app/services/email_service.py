import logging
from sqlalchemy.orm import Session

from app.repositories import EmailCacheRepository, ClassificationRepository
from app.services.gmail import fetch_and_cache_emails, refresh_user_token_if_needed
from app.services.classifier import classify_user_emails

logger = logging.getLogger(__name__)


def _serialize_emails(emails, classifications: dict) -> list[dict]:
    """Convert email models to response format."""
    return [
        {
            "thread_id": e.thread_id,
            "subject": e.subject,
            "snippet": e.snippet,
            "sender_email": e.sender_email,
            "sender_name": e.sender_name,
            "received_at": e.received_at.isoformat() if e.received_at else None,
            "bucket_id": classifications.get(e.thread_id),
        }
        for e in emails
    ]


class EmailService:
    """Service for email-related business operations."""

    def __init__(self, db: Session):
        self.db = db
        self.email_repo = EmailCacheRepository(db)
        self.classification_repo = ClassificationRepository(db)

    def get_emails(self, user_id: int, bucket_id: int | None = None) -> dict:
        """Get emails for a user, optionally filtered by bucket."""
        if bucket_id:
            thread_ids_subquery = self.classification_repo.get_thread_ids_for_bucket(
                user_id, bucket_id
            )
            emails = self.email_repo.get_for_bucket(user_id, thread_ids_subquery)
        else:
            emails = self.email_repo.get_for_user(user_id)

        thread_ids = [e.thread_id for e in emails]
        classifications = self.classification_repo.get_thread_bucket_map(user_id, thread_ids)

        return {
            "emails": _serialize_emails(emails, classifications),
            "total": len(emails),
        }

    async def refresh_emails(self, user_id: int) -> dict:
        """Fetch new emails from Gmail and classify them.

        Flow:
        1. Refresh OAuth token if needed
        2. Fetch all new emails from Gmail
        3. Classify unclassified emails
        4. Return all emails with classifications
        """
        # Refresh token if needed
        token_valid = await refresh_user_token_if_needed(self.db, user_id)
        if not token_valid:
            raise PermissionError("Failed to refresh Gmail access. Please re-authenticate.")

        # Fetch new emails from Gmail
        new_count = fetch_and_cache_emails(self.db, user_id, max_results=200)
        logger.info(f"Fetched {new_count} new emails")

        # Classify unclassified emails
        classify_result = await classify_user_emails(self.db, user_id, only_unclassified=True)
        logger.info(f"Classified {classify_result.get('classified', 0)} emails")

        # Return all emails with classifications
        emails = self.email_repo.get_for_user(user_id)
        thread_ids = [e.thread_id for e in emails]
        classifications = self.classification_repo.get_thread_bucket_map(user_id, thread_ids)

        return {
            "emails": _serialize_emails(emails, classifications),
            "total": len(emails),
            "new_classified": classify_result.get("classified", 0),
        }

    async def classify_all_emails(self, user_id: int) -> dict:
        """Re-classify all cached emails."""
        return await classify_user_emails(self.db, user_id)
