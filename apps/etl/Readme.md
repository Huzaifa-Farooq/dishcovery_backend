# Recipe Data Pipeline

A Python ETL pipeline for recipe data gathered from [RecipeDB](https://cosylab.iiitd.edu.in/recipedb/). It turns nested JSON records into typed, validated Parquet datasets for recipes and their related data.

## Stages

The orchestration in [src/main.py](src/main.py) runs each stage in sequence:

- **Ingestion** — reads JSON files from `data/raw/`.
- **Extraction** — separates recipe fields and nested ingredients, nutrition, instructions, temporal processes, utensils, and ratings while carrying `recipe_id` across datasets.
- **Staging** — writes the extracted records as Parquet under `data/staging/`, using defined Polars schemas for the nested input structures.
- **Transformation** — reshapes and normalizes the extracted data into analysis-friendly columns and rows.
- **Validation** — checks data quality, Pandera schemas, and relationships back to the recipe dataset.
- **Loading** — writes validated datasets as Parquet under `data/processed/`, then loads them into PostgreSQL in foreign-key-safe order.

## Tools and techniques

- **Python** coordinates the pipeline and handles JSON input.
- **Polars** provides typed DataFrames and writes the Parquet datasets.
- **Pandera** validates transformed Polars DataFrames against dataset schemas.
- **Regular expressions and string parsing** extract structured values from cuisine paths, serving ranges, cooking times, instructions, and ratings.
- **Quality and relationship checks** catch duplicate recipe IDs, missing recipe names, blank ingredient/utensil names, schema violations, and recipe IDs not present in the recipe dataset.

The transformed outputs cover `recipe`, `ingredients`, `nutrition`, `instructions`, `temporal_process`, `utensils`, and `ratings`.

The imports in [src/main.py](src/main.py) expect the `src` directory to be on Python's import path.

## Loading data into PostgreSQL

Install the requirements and set `DATABASE_URL` before running the pipeline. For a database published to Windows on host port 5432, for example:

```cmd
set DATABASE_URL=postgresql://postgres:postgres@localhost:5432/test_db
```

Run the Alembic migrations from the repository root before the ETL pipeline, and make sure the connection URL points to the same database. For example:

```cmd
python -m alembic -c recipy_core/alembic.ini upgrade head
```

Then run the pipeline with the `src` directory on `PYTHONPATH` (or from that directory). The loading stage writes each DataFrame to Parquet and inserts/upserts its records into the matching database table. Recipes are loaded before dependent tables. The database loader also exposes `load_records()` for lists of dictionaries, `load_dataframe()` for Polars DataFrames, `load_parquet()` for individual Parquet files, and `load_processed_directory()` for a processed-data folder.

To save Parquet only from Python, pass `load_to_database=False` to `load_processed()`.
