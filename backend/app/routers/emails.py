import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.services import EmailService
from app.services.session import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/emails", tags=["emails"])


@router.get("")
async def get_emails(
    bucket_id: int | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get emails for the current user, optionally filtered by bucket."""
    email_service = EmailService(db)
    return email_service.get_emails(user_id=current_user.id, bucket_id=bucket_id)


@router.post("/refresh")
async def refresh_emails(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Re-fetch emails from Gmail, auto-classify new ones, and return all."""
    email_service = EmailService(db)
    try:
        return await email_service.refresh_emails(user_id=current_user.id)
    except PermissionError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to refresh emails for user {current_user.id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to refresh emails: {str(e)}")


@router.post("/classify")
async def classify_emails(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Run classification on all cached emails using enabled buckets."""
    email_service = EmailService(db)
    try:
        return await email_service.classify_all_emails(user_id=current_user.id)
    except ValueError as e:
        logger.warning(f"Classification validation error for user {current_user.id}: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Classification failed for user {current_user.id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Classification failed: {str(e)}")
