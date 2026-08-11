from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.responses import RedirectResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import Base, engine, get_db
from app.models import URL
from app.schemas import URLRequest, URLResponse
from app.utils import generate_short_code


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan event that runs before the server starts accepting requests.
    We use it to automatically create all database tables based on our SQLAlchemy models.
    """
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="URL Shortener API",
    description="A simple REST API for creating and resolving shortened URLs.",
    version="1.0.0",
    lifespan=lifespan,
)

# Number of times to retry generating a short code if a collision occurs
MAX_COLLISION_RETRIES = 10


@app.get("/", include_in_schema=False)
def read_root():
    """Redirect to the API documentation so users don't see a 404 on the base URL."""
    return RedirectResponse(url="/docs")


@app.post(
    "/shorten",
    response_model=URLResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Shorten a URL",
    description="Accept a long URL and return a shortened URL with a unique short code.",
)
def shorten_url(request: URLRequest, db: Session = Depends(get_db)) -> URLResponse:
    """Create a new shortened URL entry.

    Generates a random short code, handling the unlikely case of a
    collision by retrying with a new code up to MAX_COLLISION_RETRIES
    times.  The database UNIQUE constraint is the ultimate safeguard.
    """
    original_url = str(request.url)

    # We use a retry loop because `generate_short_code()` creates a random string.
    # While statistically extremely rare (1 in 3.5 trillion), it is theoretically possible
    # to generate a code that already exists in the database.
    for _ in range(MAX_COLLISION_RETRIES):
        short_code = generate_short_code()
        new_url = URL(original_url=original_url, short_code=short_code)
        
        db.add(new_url)
        try:
            db.commit()
            db.refresh(new_url)
            
            # Construct the final clickable short URL
            short_url = f"{settings.base_url}/{short_code}"
            return URLResponse(short_code=short_code, short_url=short_url)
            
        except IntegrityError:
            # IntegrityError means the database UNIQUE constraint on `short_code` was violated.
            # Another record already uses this short code. We must roll back this transaction
            # and let the loop continue to try again with a fresh code.
            db.rollback()
            continue
        except SQLAlchemyError:
            # Any other unexpected database error (e.g., connection lost)
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An unexpected database error occurred. Please try again later.",
            )

    # Exhausted all retry attempts (practically impossible unless the DB is completely full).
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Unable to generate a unique short code. Please try again.",
    )


@app.get(
    "/{short_code}",
    summary="Redirect to original URL",
    description="Look up the short code and redirect (302) to the original URL.",
    responses={
        302: {"description": "Redirect to the original URL"},
        404: {"description": "Short URL not found"},
    },
)
def redirect_to_url(short_code: str, db: Session = Depends(get_db)):
    """Resolve a short code and issue an HTTP 302 redirect."""
    
    # Query the database for the first record matching the short_code
    url_entry = db.query(URL).filter(URL.short_code == short_code).first()
    
    if not url_entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Short URL not found",
        )
        
    # Standard HTTP 302 redirect to the original destination
    return RedirectResponse(url=url_entry.original_url, status_code=302)

