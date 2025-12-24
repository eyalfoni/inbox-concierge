from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Bucket, BucketSetting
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
    # Get default buckets
    default_buckets = db.query(Bucket).filter(Bucket.is_default == True).all()

    # Get user's custom buckets
    custom_buckets = db.query(Bucket).filter(
        Bucket.user_id == current_user.id,
        Bucket.is_default == False,
    ).all()

    # Get user's bucket settings
    settings = {
        s.bucket_id: s.is_enabled
        for s in db.query(BucketSetting).filter(
            BucketSetting.user_id == current_user.id
        ).all()
    }

    all_buckets = default_buckets + custom_buckets

    return {
        "buckets": [
            {
                "id": b.id,
                "name": b.name,
                "description": b.description,
                "is_default": b.is_default,
                "is_enabled": settings.get(b.id, True),  # Default to enabled
            }
            for b in all_buckets
        ]
    }


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_bucket(
    bucket_data: BucketCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new custom bucket."""
    # Check if user already has a bucket with this name
    existing = db.query(Bucket).filter(
        Bucket.user_id == current_user.id,
        Bucket.name == bucket_data.name,
    ).first()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You already have a bucket with this name",
        )

    bucket = Bucket(
        user_id=current_user.id,
        name=bucket_data.name,
        description=bucket_data.description,
        is_default=False,
    )
    db.add(bucket)
    db.flush()

    # Create enabled setting for this bucket
    setting = BucketSetting(
        user_id=current_user.id,
        bucket_id=bucket.id,
        is_enabled=True,
    )
    db.add(setting)
    db.commit()

    return {
        "id": bucket.id,
        "name": bucket.name,
        "description": bucket.description,
        "is_default": False,
        "is_enabled": True,
    }


@router.put("/{bucket_id}")
async def update_bucket(
    bucket_id: int,
    bucket_data: BucketUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update a custom bucket (not allowed for default buckets)."""
    bucket = db.query(Bucket).filter(Bucket.id == bucket_id).first()

    if not bucket:
        raise HTTPException(status_code=404, detail="Bucket not found")

    if bucket.is_default:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot edit default buckets",
        )

    if bucket.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your bucket")

    if bucket_data.name is not None:
        bucket.name = bucket_data.name
    if bucket_data.description is not None:
        bucket.description = bucket_data.description

    db.commit()

    return {
        "id": bucket.id,
        "name": bucket.name,
        "description": bucket.description,
        "is_default": bucket.is_default,
    }


@router.delete("/{bucket_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_bucket(
    bucket_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a custom bucket (not allowed for default buckets)."""
    bucket = db.query(Bucket).filter(Bucket.id == bucket_id).first()

    if not bucket:
        raise HTTPException(status_code=404, detail="Bucket not found")

    if bucket.is_default:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete default buckets",
        )

    if bucket.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your bucket")

    # Delete settings and the bucket
    db.query(BucketSetting).filter(BucketSetting.bucket_id == bucket_id).delete()
    db.delete(bucket)
    db.commit()


@router.patch("/{bucket_id}/toggle")
async def toggle_bucket(
    bucket_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Enable or disable a bucket for the current user."""
    bucket = db.query(Bucket).filter(Bucket.id == bucket_id).first()

    if not bucket:
        raise HTTPException(status_code=404, detail="Bucket not found")

    # Get or create setting
    setting = db.query(BucketSetting).filter(
        BucketSetting.user_id == current_user.id,
        BucketSetting.bucket_id == bucket_id,
    ).first()

    if setting:
        setting.is_enabled = not setting.is_enabled
    else:
        setting = BucketSetting(
            user_id=current_user.id,
            bucket_id=bucket_id,
            is_enabled=False,  # Was implicitly enabled, now toggling to disabled
        )
        db.add(setting)

    db.commit()

    # Check that at least one bucket remains enabled
    enabled_count = db.query(BucketSetting).filter(
        BucketSetting.user_id == current_user.id,
        BucketSetting.is_enabled == True,
    ).count()

    # Also count buckets without explicit settings (implicitly enabled)
    all_bucket_ids = [b.id for b in db.query(Bucket).filter(
        (Bucket.is_default == True) | (Bucket.user_id == current_user.id)
    ).all()]
    settings_bucket_ids = [s.bucket_id for s in db.query(BucketSetting).filter(
        BucketSetting.user_id == current_user.id
    ).all()]
    implicit_enabled = len([bid for bid in all_bucket_ids if bid not in settings_bucket_ids])

    total_enabled = enabled_count + implicit_enabled

    if total_enabled == 0:
        # Revert - can't disable all buckets
        setting.is_enabled = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one bucket must remain enabled",
        )

    return {
        "id": bucket.id,
        "is_enabled": setting.is_enabled,
    }
