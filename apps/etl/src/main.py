import os
import json
import polars as pl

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


PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE_DATA_DIR = os.path.join(PROJECT_ROOT, "data")
RAW_DIR = os.path.join(BASE_DATA_DIR, "raw")
STAGING_DIR = os.path.join(BASE_DATA_DIR, "staging")
PROCESSED_DIR = os.path.join(BASE_DATA_DIR, "processed")

processed_dfs = {
    'recipe': None,
    'ingredients': None,
    'instructions': None,
    'nutrition': None,
    'ratings': None,
    'temporal_process': None,
    'utensils': None
}
for k, v in processed_dfs.items():
    processed_dfs[k] = pl.read_parquet(os.path.join(PROCESSED_DIR, f"{k}.parquet"))

load_processed_to_postgres(processed_dfs)

exit()


# create required directories
for dir in [STAGING_DIR, PROCESSED_DIR]:
    os.makedirs(dir, exist_ok=True)

# 1. Ingestion
recipes = load_recipes_from_json(RAW_DIR)
print(f"Total recipes loaded: {len(recipes)}")

# 2. Extraction - extract relevant fields as separate key, object attributes
extracted_data = {}
for recipe in recipes:
    recipe_id, recipe_obj = extract_all(recipe)
    keys = recipe_obj.keys()
    for key in keys:
        extracted_data.setdefault(key, []).append({
            "recipe_id": recipe_id,
            "data": recipe_obj[key]
        })

# 3. Staging - save extracted data to staging directory
STAGING_SCHEMAS = {
    "recipe": RECIPE_STAGING_SCHEMA,
    "ingredients": INGREDIENTS_STAGING_SCHEMA,
    "instructions": INSTRUCTIONS_STAGING_SCHEMA,
    "nutrition": NUTRITION_STAGING_SCHEMA,
    "ratings": RATING_STAGING_SCHEMA,
    "temporal_process": TEMPORAL_STAGING_SCHEMA,
    "utensils": UTENSILS_STAGING_SCHEMA
}
# ensure schema exists
if len(set(extracted_data.keys()) - set(STAGING_SCHEMAS.keys())) > 0:
    raise ValueError("Missing staging schema for some extracted data keys")

staging_dfs = {
    key: pl.DataFrame(value, schema=STAGING_SCHEMAS[key])
    for key, value in extracted_data.items()
}
for column, column_data in staging_dfs.items():
    column_data.write_parquet(os.path.join(STAGING_DIR, f"{column}.parquet"))

# 4. Transformation - apply transformations to the staged data
transformed_dfs = {}
for column, column_data in staging_dfs.items():
    print(f"Transforming {column}...")
    transformed_dfs[column] = transform(column, column_data)

# # 5. validation
validated_dfs = validate_all(transformed_dfs)

# # 6. Load - save the validated data to processed directory
load_processed(validated_dfs, PROCESSED_DIR)
