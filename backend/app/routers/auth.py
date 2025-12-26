import logging

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import User
from app.services.auth import AuthService, get_google_auth_url
from app.services.session import create_session_token, get_current_user

logger = logging.getLogger(__name__)
settings = get_settings()
router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/google")
async def google_auth():
    """Redirect to Google OAuth consent screen."""
    auth_url = get_google_auth_url()
    return RedirectResponse(url=auth_url)


@router.get("/callback")
async def google_callback(code: str, db: Session = Depends(get_db)):
    """Handle Google OAuth callback."""
    try:
        auth_service = AuthService(db)
        user = await auth_service.handle_oauth_callback(code)

        # Create session token
        session_token = create_session_token(user.id)

        # Redirect to frontend with session token in URL
        # (cookies don't work cross-origin between Railway subdomains)
        return RedirectResponse(url=f"{settings.frontend_url}/auth/callback?token={session_token}")

    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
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
