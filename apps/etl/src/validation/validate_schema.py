from validation.pandera_schemas import (
    IngredientSchema,
    InstructionsSchema,
    NutritionSchema,
    RatingSchema,
    RecipeSchema,
    TemporalProcessSchema,
    UtensilSchema
    )

import polars as pl
import pandera as pa
import pandera.errors as pe


VALIDATION_SCHEMAS: dict[str, pa.DataFrameModel] = {
    "ingredients": IngredientSchema,
    "instructions": InstructionsSchema,
    "nutrition": NutritionSchema,
    "ratings": RatingSchema,
    "recipe": RecipeSchema,
    "temporal_process": TemporalProcessSchema,
    "utensils": UtensilSchema
}

def validate_schema(name, df: pl.DataFrame) -> pl.DataFrame:
    schema = VALIDATION_SCHEMAS.get(name)

    if schema is None:
        raise ValueError(f"No validation schema for {name}")

    try:
        valid_rows_df = schema.validate(df, lazy=True)
        # create a DataFrame with the same columns as df but no rows, and add a rejection_reason column
        invalid_rows = df.clear().with_columns(pl.lit("").alias("rejection_reason"))
        return valid_rows_df, invalid_rows
    except pe.SchemaErrors as e:
        cases = e.failure_cases
        if cases["index"].null_count() > 0:
            raise e

        reasons = (
            cases.select(
                pl.col("index").cast(pl.UInt32).alias("row_id"),
                pl.format(
                    "{}: {}", pl.col("column").fill_null("row"), pl.col("check")
                ).alias("rejection_reason"),
            )
            .group_by("row_id")
            .agg(pl.col("rejection_reason").unique())
            .with_columns(pl.col("rejection_reason").list.join("; "))
        )

        df = df.with_row_index("row_id")

        invalid_rows = df.join(reasons, on="row_id", how="inner").drop("row_id")
        valid_rows_df = df.join(reasons, on="row_id", how="anti").drop("row_id")

        return valid_rows_df, invalid_rows
