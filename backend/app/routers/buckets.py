from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.services import (
    BucketService,
    BucketNotFoundError,
    BucketPermissionError,
    BucketValidationError,
)
from app.services.session import get_current_user

router = APIRouter(prefix="/buckets", tags=["buckets"])


class BucketCreate(BaseModel):
    name: str
    description: str


class BucketUpdate(BaseModel):
    name: str | None = None
    description: str | None = None


@router.get("")
async def get_buckets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get all buckets for the current user with their enabled status."""
    bucket_service = BucketService(db)
    return bucket_service.get_all_for_user(current_user.id)


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_bucket(
    bucket_data: BucketCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new custom bucket."""
    bucket_service = BucketService(db)
    try:
        return bucket_service.create_bucket(
            user_id=current_user.id,
            name=bucket_data.name,
            description=bucket_data.description,
        )
    except BucketValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.put("/{bucket_id}")
async def update_bucket(
    bucket_id: int,
    bucket_data: BucketUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update a custom bucket (not allowed for default buckets)."""
    bucket_service = BucketService(db)
    try:
        return bucket_service.update_bucket(
            bucket_id=bucket_id,
            user_id=current_user.id,
            name=bucket_data.name,
            description=bucket_data.description,
        )
    except BucketNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except BucketValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except BucketPermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))


@router.delete("/{bucket_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_bucket(
    bucket_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a custom bucket (not allowed for default buckets)."""
    bucket_service = BucketService(db)
    try:
        bucket_service.delete_bucket(bucket_id=bucket_id, user_id=current_user.id)
    except BucketNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except BucketValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except BucketPermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))


@router.patch("/{bucket_id}/toggle")
async def toggle_bucket(
    bucket_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Enable or disable a bucket for the current user."""
    bucket_service = BucketService(db)
    try:
        return bucket_service.toggle_bucket(bucket_id=bucket_id, user_id=current_user.id)
    except BucketNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except BucketValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
