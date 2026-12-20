# Dishcovery Core

`dishcovery_core` is the shared Python package for Dishcovery's PostgreSQL schema. It contains SQLAlchemy ORM models, the declarative base, and Alembic migrations used by the API and ETL application.

## Install for local development

From the repository root, install the package in editable mode so both applications can import it:

```powershell
python -m pip install -e packages/dishcovery_core
```

The package requires Python 3.10 or later. Dependencies are declared in [pyproject.toml](pyproject.toml).

## Database migrations

Set `DATABASE_URL` to the PostgreSQL database to migrate. The Alembic environment loads the repository-root `.env` file when present. Apply the current migrations from the repository root with:

```powershell
python -m alembic -c packages/dishcovery_core/dishcovery_core/alembic.ini upgrade head
```

Migration revisions are under `dishcovery_core/alembic/versions/`. Generate and review migrations whenever the ORM schema changes; apply migrations to the intended database before running the API or ETL loader.

## Main modules

- `dishcovery_core.db.base_class` — shared SQLAlchemy declarative base.
- `dishcovery_core.models` — recipe-related and user ORM models.
- `dishcovery_core.alembic` — migration environment and revision history.

See the [repository README](../../Readme.md) for the monorepo overview and links to the API and ETL documentation.
