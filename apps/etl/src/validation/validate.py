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


def validate_all(dataframes_dict: dict[str, pl.DataFrame]) -> dict[str, pl.DataFrame]:
    # 1. Data quality validation
    # validation to reject any invalid rows
    dataframes_dict["recipe"] = validate_recipe_quality(dataframes_dict["recipe"])
    dataframes_dict["ingredients"] = validate_ingredients(dataframes_dict["ingredients"])
    dataframes_dict["utensils"] = validate_utensils(dataframes_dict["utensils"])

    # 2. Pandera schema validation
    validated_dfs = {
        key: validate_schema(key, df)
        for key, df in dataframes_dict.items()
    }

    # 3. Relationship validation
    recipes_df = validated_dfs["recipe"]
    for key, df in dataframes_dict.items():
        validate_relationship_to_recipe(df, recipes_df)

    print("All validation checks passed!")

    return validated_dfs
