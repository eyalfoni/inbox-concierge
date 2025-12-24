import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, EmailCache, Classification
from app.services.session import get_current_user
from app.services.gmail import fetch_and_cache_emails, refresh_user_token_if_needed
from app.services.classifier import classify_user_emails

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/emails", tags=["emails"])


@router.get("")
async def get_emails(
    bucket_id: int | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get emails for the current user, optionally filtered by bucket."""
    # Get cached emails
    query = db.query(EmailCache).filter(EmailCache.user_id == current_user.id)

    if bucket_id:
        # Join with classifications to filter by bucket
        classified_thread_ids = db.query(Classification.thread_id).filter(
            Classification.user_id == current_user.id,
            Classification.bucket_id == bucket_id,
        ).subquery()
        query = query.filter(EmailCache.thread_id.in_(classified_thread_ids))

    emails = query.order_by(EmailCache.received_at.desc()).all()

    # Get classifications only for returned emails (not all user classifications)
    thread_ids = [e.thread_id for e in emails]
    classifications = {}
    if thread_ids:
        classifications = {
            c.thread_id: c.bucket_id
            for c in db.query(Classification).filter(
                Classification.user_id == current_user.id,
                Classification.thread_id.in_(thread_ids),
            ).all()
        }

    return {
        "emails": [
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
        ],
        "total": len(emails),
    }


@router.post("/refresh")
async def refresh_emails(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Re-fetch emails from Gmail, auto-classify new ones, and return all."""
    # Refresh token if needed
    token_valid = await refresh_user_token_if_needed(db, current_user.id)
    if not token_valid:
        raise HTTPException(status_code=401, detail="Failed to refresh Gmail access. Please re-authenticate.")

    try:
        # Fetch new emails from Gmail
        fetch_and_cache_emails(db, current_user.id, max_results=200)

        # Auto-classify only new (unclassified) emails
        classify_result = await classify_user_emails(db, current_user.id, only_unclassified=True)
        logger.info(f"Auto-classified {classify_result.get('classified', 0)} new emails")

        # Return all emails with classifications (same format as get_emails)
        emails = db.query(EmailCache).filter(
            EmailCache.user_id == current_user.id
        ).order_by(EmailCache.received_at.desc()).all()

        thread_ids = [e.thread_id for e in emails]
        classifications = {}
        if thread_ids:
            classifications = {
                c.thread_id: c.bucket_id
                for c in db.query(Classification).filter(
                    Classification.user_id == current_user.id,
                    Classification.thread_id.in_(thread_ids),
                ).all()
            }

        return {
            "emails": [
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
            ],
            "total": len(emails),
            "new_classified": classify_result.get("classified", 0),
        }
    except Exception as e:
        logger.error(f"Failed to refresh emails for user {current_user.id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to refresh emails: {str(e)}")


@router.post("/classify")
async def classify_emails(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Run classification on all cached emails using enabled buckets."""
    try:
        result = await classify_user_emails(db, current_user.id)
        return result
    except ValueError as e:
        logger.warning(f"Classification validation error for user {current_user.id}: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Classification failed for user {current_user.id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Classification failed: {str(e)}")
