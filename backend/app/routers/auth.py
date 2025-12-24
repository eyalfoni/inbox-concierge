import logging

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import User
from app.services import auth as auth_service
from app.services.session import create_session_token, get_current_user

logger = logging.getLogger(__name__)
settings = get_settings()
router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/google")
async def google_auth():
    """Redirect to Google OAuth consent screen."""
    auth_url = auth_service.get_google_auth_url()
    return RedirectResponse(url=auth_url)


@router.get("/callback")
async def google_callback(code: str, db: Session = Depends(get_db)):
    """Handle Google OAuth callback."""
    try:
        # Exchange code for tokens
        token_data = await auth_service.exchange_code_for_tokens(code)

        access_token = token_data["access_token"]
        refresh_token = token_data.get("refresh_token")
        expires_in = token_data.get("expires_in", 3600)

        if not refresh_token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No refresh token received. Please try again.",
            )

        # Get user info from Google
        user_info = await auth_service.get_user_info(access_token)
        email = user_info["email"]
        name = user_info.get("name")

        # Get or create user
        user = auth_service.get_or_create_user(db, email, name)

        # Save OAuth tokens
        auth_service.save_oauth_tokens(db, user.id, access_token, refresh_token, expires_in)

        db.commit()

        # Create session token
        session_token = create_session_token(user.id)

        # Redirect to frontend with session cookie
        response = RedirectResponse(url=f"{settings.frontend_url}/inbox")
        response.set_cookie(
            key="session",
            value=session_token,
            httponly=True,
            secure=False,  # Set to True in production with HTTPS
            samesite="lax",
            max_age=60 * 60 * 24 * 7,  # 7 days
        )
        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"OAuth callback failed: {e}", exc_info=True)
        return RedirectResponse(url=f"{settings.frontend_url}?error=auth_failed")


@router.post("/logout")
async def logout():
    """Clear user session."""
    response = RedirectResponse(url=settings.frontend_url, status_code=status.HTTP_302_FOUND)
    response.delete_cookie(key="session")
    return response


@router.get("/me")
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """Get current authenticated user info."""
    return {
        "id": current_user.id,
        "email": current_user.email,
        "name": current_user.name,
    }
