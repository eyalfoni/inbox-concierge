from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session

from app.models import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    """Repository for User model operations."""

    def __init__(self, db: Session):
        super().__init__(User, db)

    def get_by_email(self, email: str) -> Optional[User]:
        """Get a user by email address."""
        return self.db.query(User).filter(User.email == email).first()

    def create_user(self, email: str, name: Optional[str] = None) -> User:
        """Create a new user."""
        user = User(email=email, name=name)
        self.db.add(user)
        return user

    def update_last_login(self, user: User) -> User:
        """Update the user's last login timestamp."""
        user.last_login = datetime.utcnow()
        return user
