# Dishcovery Monorepo

Dishcovery is a recipe platform maintained as a Python monorepo. The API, recipe ETL pipeline, and shared database package are developed independently and documented in their own READMEs.

## Packages

| Package | Location | Purpose | Documentation |
| --- | --- | --- | --- |
| Dishcovery API | `apps/dishcovery_api` | FastAPI application serving recipe and account endpoints. | [API README](apps/dishcovery_api/Readme.md) |
| Recipe ETL | `apps/etl` | Ingests recipe source data, transforms and validates it, then loads it into PostgreSQL. | [ETL README](apps/etl/Readme.md) |
| Dishcovery Core | `packages/dishcovery_core` | Shared SQLAlchemy models, database base, and Alembic migrations used by the applications. | [Core README](packages/dishcovery_core/Readme.md) |

## Data flow

The ETL pipeline prepares recipe records and loads them into PostgreSQL using the shared models and schema from Dishcovery Core. The API uses those same models to read recipe data and serve it to clients. PostgreSQL and Redis are available as local services through the root Docker Compose configuration.

## Local setup

From the repository root, create and activate a Python environment, then install the shared package and the dependencies for the application you plan to run. For example, for ETL development:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r apps/etl/requirements.txt
python -m pip install -e packages/dishcovery_core
```

Set `DATABASE_URL` to the PostgreSQL instance you intend to use. Do not commit credentials or production URLs. Apply the shared schema migrations before loading or serving data:

```powershell
python -m alembic -c packages/dishcovery_core/dishcovery_core/alembic.ini upgrade head
```

For API dependencies, install `apps/dishcovery_api/requirements.txt` as well. The Docker Compose file is at the repository root; its API service reads `apps/dishcovery_api/.env`, so ensure that file has suitable local settings before starting the services.

```powershell
docker compose up --build
```

For package-specific run instructions, configuration, and tests, follow the linked README for that package.
