import polars as pl





def validate_relationship_to_recipe(
        df: pl.DataFrame, 
        recipes_df: pl.DataFrame
    ) -> tuple[pl.DataFrame, pl.DataFrame]:
    """
    Validates that the recipes_df in the given DataFrame exists in the recipe DataFrame.
    """
    invalid = df.join(
        recipes_df.select("recipe_id"),
        on="recipe_id",
        how="anti",
    ).with_columns(pl.lit("recipe rejected or missing").alias("rejection_reason"))

    # exclude invalid rows from the original DataFrame
    valid_df = df.join(
        invalid.select("recipe_id"),
        on="recipe_id",
        how="anti",
    )

    return (valid_df, invalid)
