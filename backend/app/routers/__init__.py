from app.routers.auth import router as auth_router
from app.routers.emails import router as emails_router
from app.routers.buckets import router as buckets_router

__all__ = ["auth_router", "emails_router", "buckets_router"]
