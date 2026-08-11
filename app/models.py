from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class URL(Base):
    """Represents a shortened URL mapping stored in PostgreSQL."""

    __tablename__ = "urls"

    # Primary key, automatically incremented by the database
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # The destination URL that the user wants to shorten
    original_url: Mapped[str] = mapped_column(Text, nullable=False)
    
    # The generated short code (e.g., 'aB92xK'). Must be unique and indexed for fast lookups.
    short_code: Mapped[str] = mapped_column(
        String(20), nullable=False, unique=True, index=True
    )
    
    # Timestamp to record when the URL was shortened. Defaults to current UTC time.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

