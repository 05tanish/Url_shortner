from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings


# Create the SQLAlchemy engine used to communicate with PostgreSQL.
engine = create_engine(settings.database_url)


# Create a new database session for each request.
# autoflush=False gives us explicit control over when changes are sent
# to the database.
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""

    pass


def get_db():
    """
    FastAPI dependency that provides one database session per request.

    The session is always closed after the request, even if an error occurs.
    """
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()