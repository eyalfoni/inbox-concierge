import asyncio
import logging
from datetime import datetime
from sqlalchemy.orm import Session

from app.models import EmailCache, Bucket, BucketSetting, Classification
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

    # Get emails to classify
    if only_unclassified:
        # Get thread IDs that already have classifications
        classified_thread_ids = {
            c.thread_id for c in db.query(Classification.thread_id).filter(
                Classification.user_id == user_id
            ).all()
        }
        # Get only unclassified emails
        query = db.query(EmailCache).filter(EmailCache.user_id == user_id)
        if classified_thread_ids:
            query = query.filter(~EmailCache.thread_id.in_(classified_thread_ids))
        emails = query.all()
        logger.info(f"Found {len(emails)} unclassified emails for user {user_id}")
    else:
        # Get all cached emails
        emails = db.query(EmailCache).filter(EmailCache.user_id == user_id).all()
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
        db.query(Classification).filter(Classification.user_id == user_id).delete()
        logger.info("Cleared existing classifications")

    # Split emails into batches
    batches = [
        email_data[i : i + BATCH_SIZE]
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
        classifications = [
            Classification(
                user_id=user_id,
                thread_id=result.thread_id,
                bucket_id=result.bucket_id,
                classified_at=datetime.utcnow(),
            )
            for result in results
        ]
        db.add_all(classifications)
        total_classified += len(classifications)

    db.commit()
    logger.info(f"Classification complete: {total_classified}/{len(emails)} emails classified")

    return {
        "message": f"Classified {total_classified} of {len(emails)} emails",
        "classified": total_classified,
        "total": len(emails),
    }


def get_enabled_buckets(db: Session, user_id: int) -> list[Bucket]:
    """Get all buckets that are enabled for a user.

    Buckets are enabled if:
    - They have no BucketSetting (implicitly enabled), OR
    - They have a BucketSetting with is_enabled=True
    """
    # Get all buckets (default + user's custom)
    all_buckets = db.query(Bucket).filter(
        (Bucket.is_default == True) | (Bucket.user_id == user_id)
    ).all()

    # Get user's bucket settings
    settings = {
        s.bucket_id: s.is_enabled
        for s in db.query(BucketSetting).filter(
            BucketSetting.user_id == user_id
        ).all()
    }

    # Filter to only enabled buckets
    enabled_buckets = [
        b for b in all_buckets
        if settings.get(b.id, True)  # Default to enabled if no setting
    ]

    return enabled_buckets
