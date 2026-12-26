# Dishcovery

Dishcovery is a recipe discovery platform. It lets you search and filter around 100,000 recipes from 63 countries by cuisine, diet, nutrition and cooking time.

This repository is a monorepo with three parts that share one data layer:

- a **FastAPI** backend,
- a shared **core** package (SQLAlchemy models and Alembic migrations),
- an **ETL pipeline** that cleans the raw recipe data and loads it into PostgreSQL.

**Live API docs:** [https://di-35769b93eb47470a955d7f1efc76366a.ecs.eu-north-1.on.aws/docs](https://di-35769b93eb47470a955d7f1efc76366a.ecs.eu-north-1.on.aws/docs).
**Frontend:** [https://dishcovery-pink.vercel.app/](https://dishcovery-pink.vercel.app/)

## What it does

- Searches recipes by name, with filters for continent, region, country, cuisine and dietary style.
- Filters by ranges of calories, protein, fat, carbohydrates, cooking time and preparation time.
- Sorts and paginates results with a stable order, so pages don't shuffle.
- Returns full recipe detail: ingredients, instructions, nutrition, timing steps, utensils and ratings.
- Serves location and cuisine metadata (continent, region, country) to drive the filter UI.
- Uses Redis caching when it is configured. The API works the same without it.

## Dishcovery Architecture

```mermaid
flowchart TB
    user(["User's browser"])
    web["Next.js frontend<br/>Vercel"]

    subgraph cicd["CI/CD: GitHub Actions"]
        direction LR
        push["Push to master"] --> tests["API tests"] --> build["Build Docker image"]
    end

    subgraph aws["AWS eu-north-1"]
        ecr["ECR"]
        alb["Application Load Balancer"]
        api["FastAPI<br/>ECS Express Mode"]
        secrets["Secrets Manager"]
        db[("RDS PostgreSQL")]
    end

    subgraph etl["ETL pipeline: run manually"]
        direction LR
        raw["63 country<br/>JSON files"] --> extract["Extract"] --> transform["Transform<br/>Polars"] --> validate["Validate<br/>Pandera"] --> parquet["Staging<br/>Parquet"] --> load["Load<br/>upserts"]
    end

    core["dishcovery_core<br/>models and migrations"]

    user -->|loads pages| web
    user -->|API requests| alb
    alb --> api
    api --> db
    secrets -->|DATABASE_URL| api
    build -->|push image| ecr
    build -->|deploy| api
    ecr -->|pull image| api
    load --> db
    core -. shared by .-> api
    core -. shared by .-> load
```

## Repository layout

```
.
├── apps/
│   ├── dishcovery_api/      FastAPI service (package name: app)
│   └── etl/                 Data pipeline (extract, transform, validate, load)
├── packages/
│   └── dishcovery_core/     Shared models, settings and Alembic migrations
├── .github/workflows/       CI/CD (build, push, deploy)
├── .gitignore
└── docker-compose.yaml
```

Each component has its own README with setup details:

- [API](apps/dishcovery_api/README.md)
- [Core package](packages/dishcovery_core/README.md)
- [ETL pipeline](apps/etl/README.md)

## Tech stack

| Area | Tools |
|---|---|
| API | Python, FastAPI, Pydantic v2, pydantic-settings |
| Database | PostgreSQL (Amazon RDS), SQLAlchemy 2.x, Alembic |
| Cache | Redis (optional) |
| Pipeline | Polars, Pandera, Parquet staging files |
| Frontend | Next.js 14, TypeScript, HeroUI |
| Container and cloud | Docker, Amazon ECR, Amazon ECS Fargate (Express Mode), AWS Secrets Manager |
| CI/CD | GitHub Actions with OIDC (no stored AWS keys) |

## How the pieces fit together

**One schema, defined once.** The models and migrations live in `dishcovery_core`. The API and the ETL both import it, so they can't disagree about table structure, and a migration is written in exactly one place.

**Idempotent loading.** Every model declares its own `upsert_keys`, and the table's unique constraint is built from the same tuple. The loader uses `INSERT ... ON CONFLICT DO UPDATE`, so re-running the pipeline updates changed rows and leaves identical ones untouched.

**Redis is an optimisation, not a dependency.** If caching is switched off or Redis is down, requests fall back to the database.

## Deployment

A push to `master` that changes the API or core code triggers the workflow:

1. Build the Docker image from the repo root.
2. Push it to ECR, tagged with the commit SHA (tags are immutable).
3. Deploy that exact image to the ECS Express Mode service. The job waits until the new version is healthy. Express Mode rolls out changes with a canary deployment.

Security choices:

- GitHub authenticates to AWS with **OIDC** and short-lived credentials. The trust policy only accepts this repository and branch.
- The database URL lives in **AWS Secrets Manager**. The workflow only contains the secret's ARN, and ECS injects the value when a container starts.
- No `.env` file is ever copied into an image (`.dockerignore` excludes them).
- The database accepts connections only from the API service's security group.

Database migrations are currently run by hand with Alembic. An automated migration job in the pipeline is planned.

## Quick start (local)

Prerequisites: Python, PostgreSQL, Git.

```bash
# 1. Create a virtual environment and install the shared package
python -m venv .venv
python -m pip install -e packages/dishcovery_core

# 2. Install the API's dependencies
python -m pip install -r apps/dishcovery_api/requirements.txt

# 3. Configure and create the schema (see the core README)

# 4. Run the API from apps/dishcovery_api
python -m uvicorn app.main:app --reload
```

Then open <http://localhost:8000/docs>. Details are in the [API README](apps/dishcovery_api/README.md).

## Data

The raw data is not included in this repository. It is a set of 63 JSON files, one per country, with 102,895 recipes in total. Data gathered from [RecipeDB](https://cosylab.iiitd.edu.in/recipedb/)

## Roadmap

- Automated migration job in the deploy workflow.
- A test and lint job that must pass before deploying.
- User accounts, login and favourites.
- Infrastructure as code (Terraform) for the AWS setup.
- Pipeline: quarantine for rows that fail validation, a resumable batch tracker, tests.
