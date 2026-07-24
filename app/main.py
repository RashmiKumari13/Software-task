import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.api.v1.router import api_v1_router
from app.config import settings
from app.core.middleware import (
    RateLimiterMiddleware,
    RequestIDMiddleware,
    setup_exception_handlers,
)

app = FastAPI(
    title=settings.APP_NAME,
    description="Production-grade URL Audit Service with input validation, SSRF protection, configurable caching, sliding-window rate limiting, structured JSON logging, and comprehensive score metrics.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    debug=settings.DEBUG,
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID", "X-Cache", "X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset", "Retry-After"],
)

# Custom Middlewares
app.add_middleware(RateLimiterMiddleware)
app.add_middleware(RequestIDMiddleware)

# Custom Global Exception Handlers
setup_exception_handlers(app)

# Include API Routers
app.include_router(api_v1_router)

# Mount Static Web UI Dashboard if static folder exists
static_dir = os.path.join(os.path.dirname(__file__), "..", "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

    @app.get("/", include_in_schema=False)
    async def serve_index():
        return FileResponse(os.path.join(static_dir, "index.html"))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=settings.DEBUG)
