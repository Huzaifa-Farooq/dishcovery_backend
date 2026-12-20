import polars as pl



def validate_relationship_to_recipe(df: pl.DataFrame, recipes_df: pl.DataFrame) -> None:
    """
    Validates that the recipes_df in the given DataFrame exists in the recipe DataFrame.
    """
    invalid = df.join(
        recipes_df.select("recipe_id"),
        on="recipe_id",
        how="anti",
    )
    if invalid.height > 0:
        raise ValueError(f"Invalid recipe_id(s) found: {invalid.select('recipe_id').to_series().to_list()}")
