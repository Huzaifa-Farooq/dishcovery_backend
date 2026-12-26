# Dishcovery ETL

The pipeline that turns the raw recipe JSON into clean, validated rows in PostgreSQL. It uses the shared models from [`dishcovery_core`](../../packages/dishcovery_core/README.md), so it writes to exactly the schema the API reads.

## Data

The raw data is 63 JSON files, one per country, with 102,895 recipes in total. It is not stored in this repository. Data gathered from [RecipeDB](https://cosylab.iiitd.edu.in/recipedb/).

Each recipe record carries a recipe id and a source URL, plus ingredients, instructions, nutrition, utensils, timings and ratings.

## Pipeline stages

```
raw JSON  ->  extract  ->  transform  ->  validate  ->  staging (Parquet)  ->  load (PostgreSQL)
```

| Stage | What happens |
|---|---|
| Ingestion | Reads the country files. |
| Extraction | Splits each record into separate tables: recipes, ingredients, instructions, nutrition, ratings, timing steps and utensils. |
| Transformation | Cleans names and values, parses times and servings, and derives fields such as the location hierarchy. Built with Polars. |
| Validation | Checks every table against a Pandera schema before anything is written. |
| Staging | Writes the validated tables to Parquet files, which serve as a checkpoint between stages. |
| Loading | Writes each table into PostgreSQL in foreign-key order. |

## Loading behaviour

The loader is built so that it is safe to run again at any time:

- **Upserts, not inserts.** It uses `INSERT ... ON CONFLICT DO UPDATE`, with the conflict columns taken from each model's `upsert_keys`.
- **Deduplicated.** Duplicate keys within a batch are dropped before the statement runs, which would otherwise fail.
- **Strict about columns.** The loader raises an error if a table has columns the model doesn't know about, instead of silently dropping data.

## Architecture

```mermaid
flowchart TB
    raw["countries JSON files<br/>100k+ recipes"]

    subgraph etl["dishcovery_etl"]
        ingest["Ingest"]
        extract["Extract<br/>split into tables"]
        transform["Transform with Polars<br/>clean, parse, derive"]
        validate{"Pandera schema<br/>checks pass?"}
        staging[("Staging<br/>Parquet files")]
        load["Load<br/>dedupe, column check,<br/>upsert in foreign-key order"]
    end

    stop["Run stops"]
    db[("PostgreSQL")]
    core["dishcovery_core<br/>models and upsert keys"]

    raw --> ingest --> extract --> transform --> validate
    validate -->|yes| staging --> load --> db
    validate -->|no| stop
    core -. imported by .-> load
```

## Setup

From the repository root, in a virtual environment:

```bash
python -m pip install -e packages/dishcovery_core
python -m pip install -r apps/etl/requirements.txt
```

Set `DATABASE_URL` in `.env` (do not commit it), or as an environment variable. The schema must exist first: apply the migrations from the core package.

## Run

```bash
cd apps/etl/src
python main.py
```

Point the pipeline at the folder with the country files using the data path setting near the top of `main.py`.

**Trying it first.** Copy one or two country files into a separate folder and run the pipeline against that folder. One country is about 1,600 recipes on average, so it finishes quickly and shows you the loader working before you commit to the full dataset.

## Loading into the cloud database

The production database accepts connections only from the API service inside AWS, so it can't be reached directly from a laptop. To load or reload data, either run the pipeline from inside AWS (for example as a one-off task using the same network) or open access temporarily, load, and close it again.

## Known limitations and roadmap

- Rows that fail validation currently stop the run. A quarantine step that sets bad rows aside and keeps going is planned.
- Automated tests for the transformation functions.
- A decision on how many nutrients to load. Each recipe has about 160, which makes the nutrition table by far the largest. Loading a shortlist first is an option, since upserts make adding the rest later safe.
