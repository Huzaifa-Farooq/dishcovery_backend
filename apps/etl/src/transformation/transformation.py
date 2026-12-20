from transformation.transform_ingredients import transform_ingredients
from transformation.transform_instructions import transform_instructions
from transformation.transform_nutrition import transform_nutrition
from transformation.transform_recipe import transform_recipe
from transformation.transform_rating import transform_rating
from transformation.transform_temporal import transform_temporal
from transformation.transform_utensils import transform_utensils

import polars as pl


def transform(key, df: pl.DataFrame) -> pl.DataFrame:
    if key == "recipe":
        return transform_recipe(df)
    elif key == "ingredients":
        return transform_ingredients(df)
    elif key == "nutrition":
        return transform_nutrition(df)
    elif key == "instructions":
        return transform_instructions(df)
    elif key == "ratings":
        return transform_rating(df)
    elif key == "temporal_process":
        return transform_temporal(df)
    elif key == "utensils":
        return transform_utensils(df)
    else:
        print(f"Unknown transformation key: {key}")
        return df
