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
        return schema.validate(df, lazy=True)
    except pe.SchemaErrors as e:
        cases = e.failure_cases
        print(cases[["schema_context", "column", "check", "failure_case", "index"]])

        # Pull full failing rows when row indices are present
        row_ids = cases["index"].drop_nans().unique()
        bad_rows = df[row_ids]
        print("Failing rows:")
        print(bad_rows)
        import json
        with open('bad.json', 'w') as f:
            json.dump(bad_rows.to_dicts(), f, indent=4)
        raise e