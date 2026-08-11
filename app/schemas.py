from pydantic import BaseModel, field_validator, HttpUrl


class URLRequest(BaseModel):
    """Incoming request body for POST /shorten.

    Only http:// and https:// URLs are accepted.  Pydantic's HttpUrl type
    handles the heavy lifting; the field_validator converts it back to a
    plain string for storage.
    """

    url: HttpUrl

    @field_validator("url", mode="after")
    @classmethod
    def ensure_http_scheme(cls, v: HttpUrl) -> str:
        """Reject non-HTTP(S) schemes (like ftp:// or javascript:) and return the URL as a string."""
        if v.scheme not in ("http", "https"):
            raise ValueError("Only http and https URLs are allowed")
        return str(v)


class URLResponse(BaseModel):
    """Response body returned by POST /shorten."""

    short_code: str  # The generated unique identifier (e.g., 'aB92xK')
    short_url: str   # The complete, clickable short URL (e.g., 'http://localhost:8000/aB92xK')

