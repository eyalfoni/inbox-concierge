import asyncio
import logging
from sqlalchemy.orm import Session

from app.models import Bucket
from app.repositories import (
    EmailCacheRepository,
    BucketRepository,
    BucketSettingRepository,
    ClassificationRepository,
)
from app.llm import AnthropicProvider, EmailData, BucketData
from app.config import get_settings

logger = logging.getLogger(__name__)

BATCH_SIZE = 50  # Number of emails to classify per LLM call
MAX_CONCURRENT = 5  # Max parallel API calls


async def classify_user_emails(db: Session, user_id: int, only_unclassified: bool = False) -> dict:
    """Classify emails for a user using enabled buckets.

    Args:
        db: Database session
        user_id: User ID
        only_unclassified: If True, only classify emails without existing classifications.
                          If False, clear all classifications and re-classify everything.

    Returns a summary of the classification results.
    """
    settings = get_settings()

    if not settings.anthropic_api_key:
        raise ValueError("Anthropic API key not configured")

    email_repo = EmailCacheRepository(db)
    classification_repo = ClassificationRepository(db)

    # Get emails to classify
    if only_unclassified:
        classified_thread_ids = classification_repo.get_thread_ids_for_user(user_id)
        emails = email_repo.get_unclassified(user_id, classified_thread_ids)
        logger.info(f"Found {len(emails)} unclassified emails for user {user_id}")
    else:
        emails = email_repo.get_for_user(user_id)
        logger.info(f"Found {len(emails)} emails to classify for user {user_id}")

    if not emails:
        return {"message": "No emails to classify", "classified": 0}

    # Get enabled buckets for this user
    buckets = get_enabled_buckets(db, user_id)
    logger.info(f"Using {len(buckets)} enabled buckets: {[b.name for b in buckets]}")

    if not buckets:
        return {"message": "No enabled buckets", "classified": 0}

    # Convert to LLM data structures
    email_data = [
        EmailData(
            thread_id=e.thread_id,
            subject=e.subject or "",
            snippet=e.snippet or "",
            sender_email=e.sender_email or "",
            sender_name=e.sender_name,
        )
        for e in emails
    ]

    bucket_data = [
        BucketData(id=b.id, name=b.name, description=b.description)
        for b in buckets
    ]

    # Initialize the LLM provider
    provider = AnthropicProvider(api_key=settings.anthropic_api_key)

    # Clear existing classifications only when re-classifying all
    if not only_unclassified:
        classification_repo.delete_for_user(user_id)
        logger.info("Cleared existing classifications")

    # Split emails into batches
    batches = [
        email_data[i:i + BATCH_SIZE]
        for i in range(0, len(email_data), BATCH_SIZE)
    ]
    total_batches = len(batches)
    logger.info(f"Processing {total_batches} batches in parallel (max {MAX_CONCURRENT} concurrent)")

    # Process batches in parallel with semaphore for rate limiting
    semaphore = asyncio.Semaphore(MAX_CONCURRENT)

    async def process_batch(batch_num: int, batch: list[EmailData]):
        async with semaphore:
            logger.info(f"Classifying batch {batch_num}/{total_batches} ({len(batch)} emails)...")
            results = await provider.classify_emails(batch, bucket_data)
            logger.info(f"Batch {batch_num} complete: {len(results)} classifications")
            return results

    # Run all batches concurrently
    all_results = await asyncio.gather(*[
        process_batch(i + 1, batch)
        for i, batch in enumerate(batches)
    ])

    # Store all classifications
    total_classified = 0
    for results in all_results:
        classifications_data = [
            (result.thread_id, result.bucket_id)
            for result in results
        ]
        classification_repo.bulk_create(user_id, classifications_data)
        total_classified += len(classifications_data)

    db.commit()
    logger.info(f"Classification complete: {total_classified}/{len(emails)} emails classified")

    return {
        "message": f"Classified {total_classified} of {len(emails)} emails",
        "classified": total_classified,
        "total": len(emails),
    }


def get_enabled_buckets(db: Session, user_id: int) -> list[Bucket]:
    """Get all buckets that are enabled for a user."""
    bucket_repo = BucketRepository(db)
    setting_repo = BucketSettingRepository(db)

    all_buckets = bucket_repo.get_all_for_user(user_id)
    settings_map = setting_repo.get_settings_map(user_id)

    enabled_buckets = [
        b for b in all_buckets
        if settings_map.get(b.id, True)
    ]

    return enabled_buckets
