"""Root entrypoint to allow 'uvicorn main:app' as documented in README.md."""

from src.main import app

__all__ = ["app"]

if __name__ == "__main__":
    import uvicorn
    from src.config import settings
    uvicorn.run("main:app", host=settings.HOST, port=settings.PORT, reload=True)
