from typing import Generic, TypeVar, Type, Optional
from sqlalchemy.orm import Session

from app.models.base import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """Base repository with common CRUD operations."""

    def __init__(self, model: Type[ModelType], db: Session):
        self.model = model
        self.db = db

    def get(self, id: int) -> Optional[ModelType]:
        """Get a single record by ID."""
        return self.db.query(self.model).filter(self.model.id == id).first()

    def delete(self, obj: ModelType) -> None:
        """Delete a record."""
        self.db.delete(obj)

    def flush(self) -> None:
        """Flush pending changes to get IDs without committing."""
        self.db.flush()
