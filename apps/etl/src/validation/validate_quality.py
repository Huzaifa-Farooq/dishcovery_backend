import polars as pl
from loguru import logger


def validate_recipe_quality(df: pl.DataFrame) -> tuple[pl.DataFrame, pl.DataFrame]:
    """
    Validates the quality of the recipe data.
    Returns a tuple of (valid_rows, invalid_rows).
    """
    df = df.with_row_index("row_id")

    duplicate_id = pl.when(
        pl.col("recipe_id").is_duplicated()
    ).then(pl.lit("duplicate recipe_id"))

    missing_name = pl.when(
        pl.col("recipe_name").is_null()
        | (pl.col("recipe_name").str.strip_chars() == "")
    ).then(pl.lit("null or empty recipe_name"))

    invalid_rows = df.with_columns(
        pl.concat_str(
            [duplicate_id, missing_name],
            separator="; ",
            ignore_nulls=True,
        ).alias("rejection_reason")
    ).filter(pl.col("rejection_reason") != "")

    valid_rows_df = df.join(
        invalid_rows.select("row_id"),
        on="row_id",
        how="anti"
    ).drop("row_id")
    return valid_rows_df, invalid_rows


def validate_ingredients(df: pl.DataFrame) -> pl.DataFrame:
    df = df.with_row_index("row_id")

    invalid_rows = df.filter(
        pl.col("ingredient_name").is_null()
        | (pl.col("ingredient_name").str.strip_chars() == "")
    ).with_columns(
        pl.lit("null or empty ingredient_name").alias("rejection_reason"))

    warning_rows = df.filter(
        pl.col("quantity").is_null()
    )

    valid_rows_df = df.join(
        invalid_rows.select("row_id"),
        on="row_id",
        how="anti"
    ).drop("row_id")

    if warning_rows.height > 0:
        logger.warning(f"Warning: {warning_rows.height} rows with null quantity found in ingredients. These rows will be kept, but quantity will be set to 0.")

    return valid_rows_df, invalid_rows


def validate_utensils(df: pl.DataFrame) -> pl.DataFrame:
    df = df.with_row_index("row_id")

    invalid_rows = df.filter(
        pl.col("utensil_name").is_null()
        | (pl.col("utensil_name").str.strip_chars() == "")
    ).with_columns(
        pl.lit("null or empty utensil_name").alias("rejection_reason"))

    valid_rows_df = df.join(
        invalid_rows.select("row_id"),
        on="row_id",
        how="anti"
    ).drop("row_id")

    return valid_rows_df, invalid_rows
