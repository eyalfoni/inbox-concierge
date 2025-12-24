from datetime import datetime, timedelta
from typing import Optional
from urllib.parse import urlencode

import httpx
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import User, OAuthToken, Bucket, BucketSetting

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


def get_or_create_user(db: Session, email: str, name: Optional[str]) -> User:
    """Get existing user or create a new one."""
    user = db.query(User).filter(User.email == email).first()

    if not user:
        user = User(email=email, name=name)
        db.add(user)
        db.flush()  # Get the user ID

        # Set up default bucket settings for new user
        default_buckets = db.query(Bucket).filter(Bucket.is_default == True).all()
        for bucket in default_buckets:
            setting = BucketSetting(user_id=user.id, bucket_id=bucket.id, is_enabled=True)
            db.add(setting)

    user.last_login = datetime.utcnow()
    return user


def save_oauth_tokens(
    db: Session,
    user_id: int,
    access_token: str,
    refresh_token: str,
    expires_in: int,
) -> None:
    """Save or update OAuth tokens for a user."""
    expires_at = datetime.utcnow() + timedelta(seconds=expires_in)

    oauth_token = db.query(OAuthToken).filter(OAuthToken.user_id == user_id).first()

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
        db.add(oauth_token)


def get_valid_access_token(db: Session, user_id: int) -> Optional[str]:
    """Get a valid access token, refreshing if necessary."""
    oauth_token = db.query(OAuthToken).filter(OAuthToken.user_id == user_id).first()

    if not oauth_token:
        return None

    # Check if token is expired (with 5 min buffer)
    if oauth_token.expires_at < datetime.utcnow() + timedelta(minutes=5):
        return None  # Caller should handle refresh

    return oauth_token.access_token
