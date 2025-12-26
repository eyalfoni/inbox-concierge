from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.orm import Session

from app.models import OAuthToken
from app.repositories.base import BaseRepository


class OAuthTokenRepository(BaseRepository[OAuthToken]):
    """Repository for OAuthToken model operations."""

    def __init__(self, db: Session):
        super().__init__(OAuthToken, db)

    def get_by_user_id(self, user_id: int) -> Optional[OAuthToken]:
        """Get OAuth token for a user."""
        return self.db.query(OAuthToken).filter(OAuthToken.user_id == user_id).first()

    def upsert(
        self,
        user_id: int,
        access_token: str,
        refresh_token: str,
        expires_in: int,
    ) -> OAuthToken:
        """Create or update OAuth token for a user."""
        expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
        oauth_token = self.get_by_user_id(user_id)

        if oauth_token:
            oauth_token.access_token = access_token
            oauth_token.refresh_token = refresh_token
            oauth_token.expires_at = expires_at
        else:
            oauth_token = OAuthToken(
                user_id=user_id,
                access_token=access_token,
                refresh_token=refresh_token,
                expires_at=expires_at,
            )
            self.db.add(oauth_token)

        return oauth_token

    def update_access_token(
        self,
        oauth_token: OAuthToken,
        access_token: str,
        expires_in: int,
    ) -> OAuthToken:
        """Update access token after refresh."""
        oauth_token.access_token = access_token
        oauth_token.expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
        return oauth_token

    def is_expired(self, oauth_token: OAuthToken, buffer_minutes: int = 5) -> bool:
        """Check if token is expired (with buffer)."""
        return oauth_token.expires_at < datetime.utcnow() + timedelta(minutes=buffer_minutes)
