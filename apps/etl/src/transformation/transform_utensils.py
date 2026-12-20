import polars as pl


def transform_utensils(df: pl.DataFrame) -> pl.DataFrame:
    df = df.explode('data')
    df = df.with_columns([
        pl.col("data").map_elements(lambda x: None if x == "No Utensils Found" else x, return_dtype=pl.Utf8)
    ]).rename({"data": "utensil_name"})
    return df
