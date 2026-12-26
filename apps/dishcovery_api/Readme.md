# Dishcovery API

The FastAPI service behind Dishcovery. It serves recipe search, recipe detail and filter metadata from PostgreSQL, using the shared models in [`dishcovery_core`](../../packages/dishcovery_core/README.md).

## Endpoints

Open [`/docs`](https://di-35769b93eb47470a955d7f1efc76366a.ecs.eu-north-1.on.aws/docs) on a running instance for the complete, interactive OpenAPI reference, including exact paths and response shapes. Routes below are relative to the v1 recipe router.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness check. Does not touch the database. Used by the load balancer. |
| GET | `/search` | Search recipes with filters, sorting and pagination. |
| GET | `/by_id/{recipe_id}` | Full detail for one recipe. |
| GET | `/filters_metadata` | Continent, region and country tree for the filter UI. |
| GET | `/continents` | List of continents. |
| GET | `/regions` | Regions. |
| GET | `/countries?region=` | Countries in a region. |
| GET | `/cuisines?continent=&region=` | Cuisines for a continent and region. |
| GET | `/dietary_styles` | Dietary styles. |

### Search parameters

- Text and categories: `recipe_name`, `continent`, `region`, `country`, `cuisine`, `dietary_style`
- Nutrition ranges: `min_calories`/`max_calories`, `min_protein`/`max_protein`, `min_fat`/`max_fat`, `min_carb`/`max_carb`
- Time ranges: `min_cooking_time`/`max_cooking_time`, `min_prep_time`/`max_prep_time`
- Ordering: `sort_by` (a fixed list of allowed fields) and `descending`
- Pagination: page and page size

### Requests rate limiting
Recipe requests are rate limited by using FastAPI middleware to 30 requests/minute using user's IP address.

## Configuration

Settings are read with pydantic-settings from environment variables, falling back to a `.env` file in the working directory. Real environment variables take precedence.

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | PostgreSQL connection URL. Required. |
| `PROJECT_NAME` | Title shown in the API docs. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Lifetime of access tokens. |
| `DEBUG` | Debug mode. Keep `false` outside local development. |
| `CORS_ORIGINS` | Comma-separated list of allowed browser origins. |
| `CACHE_ENABLED` | `true` to use Redis, `false` to skip the cache entirely. |
| `REDIS_URL` | Redis connection URL, used only when caching is enabled. |
| `CACHE_VERSION` | Part of every cache key. Change it to invalidate all cached data. |

Todos: Add purpose of auth related vars once implemented

Create a `.env` for local work and never commit it.

## Architecture
```mermaid
flowchart TB
    client["Client<br/>Next.js frontend or Swagger UI"]
    health["GET /health<br/>no database access"]

    subgraph api["dishcovery_api: FastAPI"]
        limit["Rate limiting<br/>30 requests/min per IP"]
        routes["v1 recipe routes"]
        cache{"Cache enabled<br/>and hit?"}
        query["Database query"]
    end

    redis[("Redis<br/>optional")]
    db[("PostgreSQL")]
    core["dishcovery_core<br/>models and DB settings"]

    client --> limit --> routes --> cache
    client --> health
    cache -->|yes| response["JSON response"]
    cache -->|no| query
    cache -. reads .-> redis
    query --> db
    query -. stores result if enabled .-> redis
    query --> response
    core -. imported by .-> query

```
If Redis is unreachable, the API logs a warning and reads from PostgreSQL.
## Run locally

From the repository root:

```bash
python -m venv .venv
python -m pip install -e packages/dishcovery_core
python -m pip install -r apps/dishcovery_api/requirements.txt
```

Create the schema once with Alembic (see the core README), then start the API from `apps/dishcovery_api`:

```bash
python -m uvicorn app.main:app --reload
```

Using `python -m` makes sure the virtual environment's interpreter is the one that runs.

## Run with Docker

Build from the repository root, because the image needs both this app and the core package:

```bash
docker build -f apps/dishcovery_api/Dockerfile -t dishcovery-api:local .

docker run --rm -p 8000:8000 dishcovery-api:local
```

The image uses Python 3.11 slim, installs dependencies before copying the code for better layer caching, and runs as a non-root user. The .env file is copied.

## Caching

Responses for search, recipe detail and metadata can be cached in Redis, with different lifetimes per route. Keys include a version prefix. Hit and miss counters are kept so the effect of the cache can be measured.

The cache never stores per-user data. Any user-specific field, such as whether a recipe is a favourite, is applied after the cached response is read.

If Redis is unreachable, the API logs a warning and serves the request from the database.

## Deployment

Pushes to `master` build the image, push it to Amazon ECR and update the ECS Express Mode service. In AWS:

- The container listens on port `8000`, and the health check path is `/health`.
- `DATABASE_URL` is injected from AWS Secrets Manager.
- `CACHE_ENABLED` is `false`, so no Redis instance is needed.

See the [root README](../../README.md) for the full pipeline.