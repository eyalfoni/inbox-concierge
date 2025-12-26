from typing import Optional
from urllib.parse import urlencode

import httpx
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import User
from app.repositories import (
    UserRepository,
    OAuthTokenRepository,
    BucketRepository,
    BucketSettingRepository,
)

settings = get_settings()

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v2/userinfo"

# Scopes needed for Gmail read access
SCOPES = [
    "openid",
    "email",
    "profile",
    "https://www.googleapis.com/auth/gmail.readonly",
]


def get_google_auth_url() -> str:
    """Generate the Google OAuth authorization URL."""
    params = {
        "client_id": settings.google_client_id,
        "redirect_uri": settings.google_redirect_uri,
        "response_type": "code",
        "scope": " ".join(SCOPES),
        "access_type": "offline",  # Get refresh token
        "prompt": "consent",  # Always show consent to get refresh token
    }
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"


async def exchange_code_for_tokens(code: str) -> dict:
    """Exchange authorization code for access and refresh tokens."""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            GOOGLE_TOKEN_URL,
            data={
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": settings.google_redirect_uri,
            },
        )
        response.raise_for_status()
        return response.json()


async def get_user_info(access_token: str) -> dict:
    """Get user info from Google using access token."""
    async with httpx.AsyncClient() as client:
        response = await client.get(
            GOOGLE_USERINFO_URL,
            headers={"Authorization": f"Bearer {access_token}"},
        )
        response.raise_for_status()
        return response.json()


async def refresh_access_token(refresh_token: str) -> dict:
    """Refresh an expired access token."""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            GOOGLE_TOKEN_URL,
            data={
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "refresh_token": refresh_token,
                "grant_type": "refresh_token",
            },
        )
        response.raise_for_status()
        return response.json()


class AuthService:
    """Service for authentication-related business operations.

    This service owns the transaction boundary for auth operations.
    All commits happen here, not in routers.
    """

    def __init__(self, db: Session):
        self.db = db
        self.user_repo = UserRepository(db)
        self.token_repo = OAuthTokenRepository(db)
        self.bucket_repo = BucketRepository(db)
        self.setting_repo = BucketSettingRepository(db)

    async def handle_oauth_callback(self, code: str) -> User:
        """Handle the complete OAuth callback flow.

        Exchanges code for tokens, gets user info, creates/updates user,
        saves tokens, and commits the transaction.

        Returns the authenticated user.
        """
        # Exchange code for tokens
        token_data = await exchange_code_for_tokens(code)

        access_token = token_data["access_token"]
        refresh_token = token_data.get("refresh_token")
        expires_in = token_data.get("expires_in", 3600)

        if not refresh_token:
            raise ValueError("No refresh token received. Please try again.")

        # Get user info from Google
        user_info = await get_user_info(access_token)
        email = user_info["email"]
        name = user_info.get("name")

        # Get or create user
        user = self._get_or_create_user(email, name)

        # Save OAuth tokens
        self.token_repo.upsert(
            user_id=user.id,
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=expires_in,
        )

        self.db.commit()

        return user

    def _get_or_create_user(self, email: str, name: Optional[str]) -> User:
        """Get existing user or create a new one (internal helper)."""
        user = self.user_repo.get_by_email(email)

        if not user:
            user = self.user_repo.create_user(email=email, name=name)
            self.user_repo.flush()  # Get the user ID

            # Set up default bucket settings for new user
            default_buckets = self.bucket_repo.get_defaults()
            for bucket in default_buckets:
                self.setting_repo.create_setting(
                    user_id=user.id, bucket_id=bucket.id, is_enabled=True
                )

        self.user_repo.update_last_login(user)
        return user
