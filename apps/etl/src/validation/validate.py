from validation.validate_schema import validate_schema
from validation.validate_quality import (
    validate_recipe_quality,
    validate_ingredients,
    validate_utensils
)
from validation.validate_relationships import (
    validate_relationship_to_recipe,
)

import polars as pl
from loguru import logger
import os


def validate_all(dataframes_dict: dict[str, pl.DataFrame], quarantine_dir: str) -> dict[str, pl.DataFrame]:
    quarantine = {key: [] for key in dataframes_dict}
    # 1. Data quality validation
    quality_checks = {
        "recipe": validate_recipe_quality,
        "ingredients": validate_ingredients,
        "utensils": validate_utensils
    }
    for key, check_ftn in quality_checks.items():
        valid_rows, invalid_rows = check_ftn(dataframes_dict[key])
        if invalid_rows.height > 0:
            logger.warning(
                "{} rows of {} rejected due to quality checks. These rows will be quarantined.",
                invalid_rows.height, key
            )
        dataframes_dict[key] = valid_rows
        quarantine[key].append(invalid_rows)

    # 2. Pandera schema validation
    logger.info("Validating schema of all tables...")
    validated_dfs = {}
    for key, df in dataframes_dict.items():
        validated_dfs[key], invalid_rows = validate_schema(key, df)
        if invalid_rows.height > 0:
            logger.warning(
                "{} rows of {} rejected due to schema validation. These rows will be quarantined.",
                invalid_rows.height, key
            )
        quarantine[key].append(invalid_rows)

    # 3. Relationship validation
    recipes_df = validated_dfs["recipe"]
    for key, df in validated_dfs.items():
        if key == "recipe":
            continue
        logger.info("Validating relationship of {} to recipe...", key)
        validated_dfs[key], invalid_rows = validate_relationship_to_recipe(df, recipes_df)
        if invalid_rows.height > 0:
            logger.warning(
                "{} rows of {} rejected. These rows will be quarantined.",
                invalid_rows.height, key
            )
        quarantine[key].append(invalid_rows)

    save_quarantine(quarantine, quarantine_dir)
    logger.info("All validation checks passed!")

    return validated_dfs


def save_quarantine(quarantine: dict[str, list[pl.DataFrame]], quarantine_dir: str) -> None:
    for key, frames in quarantine.items():
        path = os.path.join(quarantine_dir, f"{key}.ndjson")

        for i, frame in enumerate(frames):
            if 'row_id' in frame.columns:
                frames[i] = frame.drop('row_id')

        for i, frame in enumerate(frames):
            logger.debug("{} frame {}: {}", key, i, frame.columns)

        rejected = pl.concat(frames, how="vertical_relaxed")
        if rejected.height == 0:
            continue

        rejected.write_ndjson(path)
        logger.warning("{} rows of {} quarantined in {}", rejected.height, key, path)
    