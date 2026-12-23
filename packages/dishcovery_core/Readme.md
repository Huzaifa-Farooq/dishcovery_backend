# dishcovery_core

The shared data layer for Dishcovery: SQLAlchemy models, database settings and Alembic migrations. Both the API and the ETL pipeline install this package, so there is exactly one definition of the schema.

## What is inside

```
dishcovery_core/
├── dishcovery_core/    The importable package
|   ├── alembic/        Migration environment and versions
│   ├── db/             Declarative base
│   |── models/         DB models
|   └── alembic.ini
└── pyproject.toml
```

## Models

| Model | Natural key used for upserts | Notes |
|---|---|---|
| `Recipe` | `recipe_id` | Root table. Holds names, location, cuisine, dietary style, timings, servings and whole-recipe totals for calories, protein, fat and carbohydrates. |
| `Ingredient` | `recipe_id`, `ingredient_no` | Ingredients in order. |
| `Instruction` | `recipe_id`, `step_no` | Cooking steps in order. |
| `Nutrition` | `recipe_id`, `nutrient` | Composite primary key. |
| `Rating` | `recipe_id` | At most one rating summary per recipe. |
| `TemporalProcess` | `recipe_id`, `step_no` | Timing steps. |
| `Utensil` | `recipe_id`, `utensil_name` | Utensils used by a recipe. |

All foreign keys use `ON DELETE CASCADE`, so deleting a recipe removes its related rows.

## Design Choices

**Upsert keys live on the models.** Each model has an `upsert_keys` class variable, and its unique constraint is built from that same tuple. The ETL loader reads the keys from the model, so a change is made in one place. A database-free test checks that every model's `upsert_keys` match its primary key or one of its unique constraints.

## Install

From the repository root, in a virtual environment:

```bash
python -m pip install -e packages/dishcovery_core
```

Use the editable install while developing. The Docker image installs the package normally.

## Migrations

Alembic reads the database URL from `DATABASE_URL` (environment variable or `.env`), not from `alembic.ini`. Run the commands from the directory that contains `alembic.ini`.

```bash
# Show the current revision
alembic current

# Apply all migrations
alembic upgrade head

# Create a migration after changing the models
alembic revision --autogenerate -m "describe the change"
```

To target a different database for one terminal session, set the variable instead of editing a file (Windows Command Prompt shown):

```
set DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DB_NAME
alembic upgrade head
```

The first migration enables the `pg_trgm` extension, so the database role must be allowed to create extensions (the RDS master user is).

### Safe schema changes

During a deploy, old API containers keep serving while a migration runs. So prefer changes that old code tolerates: adding a column is safe. For a rename or drop, add the new column and deploy, then remove the old one in a later release.
