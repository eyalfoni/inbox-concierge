from typing import Optional
from sqlalchemy.orm import Session

from app.models import Bucket, BucketSetting
from app.repositories.base import BaseRepository


class BucketRepository(BaseRepository[Bucket]):
    """Repository for Bucket model operations."""

    def __init__(self, db: Session):
        super().__init__(Bucket, db)

    def get_defaults(self) -> list[Bucket]:
        """Get all default (system) buckets."""
        return self.db.query(Bucket).filter(Bucket.is_default == True).all()

    def get_user_custom_buckets(self, user_id: int) -> list[Bucket]:
        """Get user's custom (non-default) buckets."""
        return self.db.query(Bucket).filter(
            Bucket.user_id == user_id,
            Bucket.is_default == False,
        ).all()

    def get_all_for_user(self, user_id: int) -> list[Bucket]:
        """Get all buckets available to a user (defaults + custom)."""
        return self.db.query(Bucket).filter(
            (Bucket.is_default == True) | (Bucket.user_id == user_id)
        ).all()

    def get_by_name_for_user(self, user_id: int, name: str) -> Optional[Bucket]:
        """Check if user has a bucket with this name."""
        return self.db.query(Bucket).filter(
            Bucket.user_id == user_id,
            Bucket.name == name,
        ).first()

    def create_bucket(
        self,
        user_id: int,
        name: str,
        description: str,
        is_default: bool = False,
    ) -> Bucket:
        """Create a new bucket."""
        bucket = Bucket(
            user_id=user_id,
            name=name,
            description=description,
            is_default=is_default,
        )
        self.db.add(bucket)
        return bucket


class BucketSettingRepository(BaseRepository[BucketSetting]):
    """Repository for BucketSetting model operations."""

    def __init__(self, db: Session):
        super().__init__(BucketSetting, db)

    def get_for_user(self, user_id: int) -> list[BucketSetting]:
        """Get all bucket settings for a user."""
        return self.db.query(BucketSetting).filter(
            BucketSetting.user_id == user_id
        ).all()

    def get_settings_map(self, user_id: int) -> dict[int, bool]:
        """Get bucket settings as a dict mapping bucket_id -> is_enabled."""
        settings = self.get_for_user(user_id)
        return {s.bucket_id: s.is_enabled for s in settings}

    def get_for_user_and_bucket(
        self,
        user_id: int,
        bucket_id: int,
    ) -> Optional[BucketSetting]:
        """Get specific bucket setting for a user."""
        return self.db.query(BucketSetting).filter(
            BucketSetting.user_id == user_id,
            BucketSetting.bucket_id == bucket_id,
        ).first()

    def create_setting(
        self,
        user_id: int,
        bucket_id: int,
        is_enabled: bool = True,
    ) -> BucketSetting:
        """Create a new bucket setting."""
        setting = BucketSetting(
            user_id=user_id,
            bucket_id=bucket_id,
            is_enabled=is_enabled,
        )
        self.db.add(setting)
        return setting

    def delete_for_bucket(self, bucket_id: int) -> int:
        """Delete all settings for a bucket. Returns count of deleted rows."""
        return self.db.query(BucketSetting).filter(
            BucketSetting.bucket_id == bucket_id
        ).delete()

    def count_enabled_for_user(self, user_id: int) -> int:
        """Count explicitly enabled bucket settings for a user."""
        return self.db.query(BucketSetting).filter(
            BucketSetting.user_id == user_id,
            BucketSetting.is_enabled == True,
        ).count()
