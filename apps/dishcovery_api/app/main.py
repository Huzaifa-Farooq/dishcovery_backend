from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import recipe
from app.api.v1 import auth
from app.core.cache import ping, cache_stats
from app.core.config import Settings
from app.core.rate_limit import limit_api_requests

settings = Settings()
app = FastAPI(
    title=settings.PROJECT_NAME,
    debug=settings.DEBUG,
)

# middlewares
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET"],    # allow GET only.
    allow_headers=["*"],    # allow all headers
)
app.middleware("http")(limit_api_requests)

# include routes from recipe.py
app.include_router(recipe.router, prefix="/api/v1/recipes", tags=["recipes"])
app.include_router(auth.router, prefix="/api/v1", tags=["auth"])


@app.get("/health", tags=["ops"])
def health():
    return {"status": "ok"}


@app.get("/health/cache", tags=["ops"])
def health_cache():
    """Cache status and hit rate. Redis being down is reported, not fatal."""
    return {"redis_reachable": ping(), **cache_stats()}

