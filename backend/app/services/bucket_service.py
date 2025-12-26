from sqlalchemy.orm import Session

from app.models import Bucket, BucketSetting
from app.repositories import BucketRepository, BucketSettingRepository, ClassificationRepository


class BucketNotFoundError(Exception):
    """Raised when a bucket is not found."""
    pass


class BucketPermissionError(Exception):
    """Raised when user doesn't have permission to modify a bucket."""
    pass


class BucketValidationError(Exception):
    """Raised when bucket validation fails."""
    pass


class BucketService:
    """Service for bucket-related business operations.

    This service owns the transaction boundary for bucket operations.
    All commits happen here, not in routers.
    """

    def __init__(self, db: Session):
        self.db = db
        self.bucket_repo = BucketRepository(db)
        self.setting_repo = BucketSettingRepository(db)
        self.classification_repo = ClassificationRepository(db)

    def get_all_for_user(self, user_id: int) -> dict:
        """Get all buckets for a user with their enabled status."""
        default_buckets = self.bucket_repo.get_defaults()
        custom_buckets = self.bucket_repo.get_user_custom_buckets(user_id)
        settings = self.setting_repo.get_settings_map(user_id)

        all_buckets = default_buckets + custom_buckets

        return {
            "buckets": [
                {
                    "id": b.id,
                    "name": b.name,
                    "description": b.description,
                    "is_default": b.is_default,
                    "is_enabled": settings.get(b.id, True),
                }
                for b in all_buckets
            ]
        }

    def create_bucket(self, user_id: int, name: str, description: str) -> dict:
        """Create a new custom bucket for a user."""
        # Validate name uniqueness
        existing = self.bucket_repo.get_by_name_for_user(user_id, name)
        if existing:
            raise BucketValidationError("You already have a bucket with this name")

        # Create bucket
        bucket = self.bucket_repo.create_bucket(
            user_id=user_id,
            name=name,
            description=description,
        )
        self.bucket_repo.flush()

        # Create enabled setting
        self.setting_repo.create_setting(
            user_id=user_id,
            bucket_id=bucket.id,
            is_enabled=True,
        )

        self.db.commit()

        return {
            "id": bucket.id,
            "name": bucket.name,
            "description": bucket.description,
            "is_default": False,
            "is_enabled": True,
        }

    def update_bucket(
        self,
        bucket_id: int,
        user_id: int,
        name: str | None = None,
        description: str | None = None,
    ) -> dict:
        """Update a custom bucket."""
        bucket = self.bucket_repo.get(bucket_id)

        if not bucket:
            raise BucketNotFoundError("Bucket not found")

        if bucket.is_default:
            raise BucketValidationError("Cannot edit default buckets")

        if bucket.user_id != user_id:
            raise BucketPermissionError("Not your bucket")

        if name is not None:
            bucket.name = name
        if description is not None:
            bucket.description = description

        self.db.commit()

        return {
            "id": bucket.id,
            "name": bucket.name,
            "description": bucket.description,
            "is_default": bucket.is_default,
        }

    def delete_bucket(self, bucket_id: int, user_id: int) -> None:
        """Delete a custom bucket."""
        bucket = self.bucket_repo.get(bucket_id)

        if not bucket:
            raise BucketNotFoundError("Bucket not found")

        if bucket.is_default:
            raise BucketValidationError("Cannot delete default buckets")

        if bucket.user_id != user_id:
            raise BucketPermissionError("Not your bucket")

        # Delete classifications, settings, and the bucket
        self.classification_repo.delete_for_bucket(bucket_id)
        self.setting_repo.delete_for_bucket(bucket_id)
        self.bucket_repo.delete(bucket)

        self.db.commit()

    def toggle_bucket(self, bucket_id: int, user_id: int) -> dict:
        """Enable or disable a bucket for a user."""
        bucket = self.bucket_repo.get(bucket_id)

        if not bucket:
            raise BucketNotFoundError("Bucket not found")

        # Get or create setting
        setting = self.setting_repo.get_for_user_and_bucket(user_id, bucket_id)

        if setting:
            setting.is_enabled = not setting.is_enabled
        else:
            setting = self.setting_repo.create_setting(
                user_id=user_id,
                bucket_id=bucket_id,
                is_enabled=False,  # Was implicitly enabled, now toggling to disabled
            )

        self.db.commit()

        # Check that at least one bucket remains enabled
        enabled_count = self.setting_repo.count_enabled_for_user(user_id)

        # Also count buckets without explicit settings (implicitly enabled)
        all_buckets = self.bucket_repo.get_all_for_user(user_id)
        all_bucket_ids = [b.id for b in all_buckets]
        settings_map = self.setting_repo.get_settings_map(user_id)
        implicit_enabled = len([bid for bid in all_bucket_ids if bid not in settings_map])

        total_enabled = enabled_count + implicit_enabled

        if total_enabled == 0:
            # Revert - can't disable all buckets
            setting.is_enabled = True
            self.db.commit()
            raise BucketValidationError("At least one bucket must remain enabled")

        return {
            "id": bucket.id,
            "is_enabled": setting.is_enabled,
        }
