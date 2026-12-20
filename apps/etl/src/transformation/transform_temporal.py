import polars as pl


renamed_cols_map = {
    "Process Number": "step_no",
    "Stage": "stage",
    "Description": "description",
}

def transform_temporal(df: pl.DataFrame) -> pl.DataFrame:
    df = df.explode('data').unnest()
    df = df.rename(renamed_cols_map)
    return df
