import os
import json
import polars as pl
from loguru import logger
import argparse
import time

from utils.logger import setup_logging, step


from ingestion.load_recipes import load_recipes_from_json
from extraction.extract_recipes import extract_all
from transformation.transformation import transform
from validation.validate import validate_all
from loading.load_processed import load_processed
from loading.postgres import load_processed_to_postgres
from validation.schemas import (
    RECIPE_STAGING_SCHEMA,
    INGREDIENTS_STAGING_SCHEMA,
    INSTRUCTIONS_STAGING_SCHEMA,
    NUTRITION_STAGING_SCHEMA,
    RATING_STAGING_SCHEMA,
    TEMPORAL_STAGING_SCHEMA,
    UTENSILS_STAGING_SCHEMA
)

STAGING_SCHEMAS = {
    "recipe": RECIPE_STAGING_SCHEMA,
    "ingredients": INGREDIENTS_STAGING_SCHEMA,
    "instructions": INSTRUCTIONS_STAGING_SCHEMA,
    "nutrition": NUTRITION_STAGING_SCHEMA,
    "ratings": RATING_STAGING_SCHEMA,
    "temporal_process": TEMPORAL_STAGING_SCHEMA,
    "utensils": UTENSILS_STAGING_SCHEMA
}

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE_DATA_DIR = os.path.join(PROJECT_ROOT, "data")
LOG_DIR = os.path.join(PROJECT_ROOT, "logs")
RAW_DIR = os.path.join(BASE_DATA_DIR, "raw")
STAGING_DIR = os.path.join(BASE_DATA_DIR, "staging")
PROCESSED_DIR = os.path.join(BASE_DATA_DIR, "processed")
QUARANTINE_DIR = os.path.join(BASE_DATA_DIR, "quarantine")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Dishcovery ETL pipeline")
    parser.add_argument("--data-dir", help="folder with the raw JSON files", required=False)
    parser.add_argument("--verbose", action="store_true", help="show debug messages", default=False)
    return parser.parse_args()


def ingest(raw_data_dir):
    logger.info("Reading raw files from {}".format(raw_data_dir))
    recipes = load_recipes_from_json(raw_data_dir, limit=None)
    if not recipes:
        raise ValueError(f"No recipes found in {raw_data_dir}")

    logger.info("Loaded {} recipes".format(len(recipes)))
    return recipes


def extract(recipes: list) -> dict[str, list]:
    """
    extract relevant fields as separate key, object attributes
    """
    extracted = {}
    for recipe in recipes:
        recipe_id, recipe_obj = extract_all(recipe)
        for key, data in recipe_obj.items():
            extracted.setdefault(key, []).append(
                {
                    "recipe_id": recipe_id, 
                    "data": data
                }
            )

    logger.info("Split {:,} recipes into {} tables", len(recipes), len(extracted))
    return extracted


def stage(extracted: dict[str, list]) -> dict[str, pl.DataFrame]:
    """
    save extracted data to staging directory
    """
    # ensure schema exists
    missing = set(extracted) - set(STAGING_SCHEMAS)
    if missing:
        raise ValueError(f"Missing staging schema for: {sorted(missing)}")

    staging_dfs = {}
    for key, records in extracted.items():
        df = pl.DataFrame(records, schema=STAGING_SCHEMAS[key])
        path = os.path.join(STAGING_DIR, f"{key}.parquet")
        df.write_parquet(path)
        logger.info("{} {} records written to {}", key, df.height, os.path.basename(path))
        staging_dfs[key] = df
    return staging_dfs


def transform_all(staging_dfs: dict[str, pl.DataFrame]) -> dict[str, pl.DataFrame]:
    """
    Transformation - apply transformations to the staged data
    """
    transformed = {}
    for key, df in staging_dfs.items():
        logger.info("Transforming {}...", key)
        transformed[key] = transform(key, df)
        logger.info("{}: {:,} -> {:,} rows", key, df.height, transformed[key].height)
    return transformed


def main() -> None:
    args = parse_args()
    setup_logging(LOG_DIR, args.verbose)
    started = time.perf_counter()
    logger.info("Dishcovery ETL started. Logs are saved in {}", LOG_DIR)

    for directory in (STAGING_DIR, PROCESSED_DIR, LOG_DIR, QUARANTINE_DIR):
        os.makedirs(directory, exist_ok=True)

    with step("1/6 Ingestion", "reading the raw recipe files"):
        recipes = ingest(args.data_dir or RAW_DIR)

    with step("2/6 Extraction", "splitting each recipe into tables"):
        extracted = extract(recipes)

    with step("3/6 Staging", "saving extracted data as Parquet"):
        staging_dfs = stage(extracted)

    with step("4/6 Transformation", "cleaning and deriving fields"):
        transformed_dfs = transform_all(staging_dfs)

    with step("5/6 Validation", "checking quality, schema and relationships"):
        validated_dfs = validate_all(transformed_dfs, QUARANTINE_DIR)

    with step("6/6 Save", "writing validated data to the processed folder"):
        load_processed(validated_dfs, PROCESSED_DIR, True)

    logger.info("-" * 60)
    logger.success("Pipeline completed in {:.2f}s", time.perf_counter() - started)
    for key, df in validated_dfs.items():
        logger.info("  {:<18} {:>10,} rows", key, df.height)


if __name__ == "__main__":
    main()
