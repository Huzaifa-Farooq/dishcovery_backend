import polars as pl


def validate_recipe_quality(df: pl.DataFrame) -> pl.DataFrame:
    if df["recipe_id"].n_unique() != df.height:
        raise ValueError("Duplicate recipe_id found in recipes")

    if df["recipe_name"].is_null().any():
        raise ValueError("Null recipe names found in recipes")

    return df


def validate_ingredients(df: pl.DataFrame) -> pl.DataFrame:
    df = df.with_row_index("row_id")

    invalid_rows = df.filter(
        pl.col("ingredient_name").is_null()
        | (pl.col("ingredient_name").str.strip_chars() == "")
    )

    warning_rows = df.filter(
        pl.col("quantity").is_null()
    )

    valid_rows_df = df.join(
        invalid_rows.select("row_id"),
        on="row_id",
        how="anti"
    ).drop("row_id")

    if invalid_rows.height > 0:
        print(f"Invalid: {invalid_rows.height} rows with null or empty ingredient_name found in ingredients. These rows will be dropped.")
        print(invalid_rows)

    if warning_rows.height > 0:
        print(f"Warning: {warning_rows.height} rows with null quantity found in ingredients. These rows will be kept, but quantity will be set to 0.")
        print(warning_rows)

    return valid_rows_df


def validate_utensils(df: pl.DataFrame) -> pl.DataFrame:
    df = df.with_row_index("row_id")

    invalid_rows = df.filter(
        pl.col("utensil_name").is_null()
        | (pl.col("utensil_name").str.strip_chars() == "")
    )

    valid_rows_df = df.join(
        invalid_rows.select("row_id"),
        on="row_id",
        how="anti"
    ).drop("row_id")

    if invalid_rows.height > 0:
        print(f"Invalid: {invalid_rows.height} rows with null or empty utensil_name found in utensils. These rows will be dropped.")
        print(invalid_rows)

    return valid_rows_df
