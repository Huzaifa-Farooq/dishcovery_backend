import polars as pl


RENAME_COLS_MAP = {
    "Ingredient Name": "ingredient_name",
    "Quantity": "quantity",
    "Unit": "unit",
    "State": "state",
    "Energy (kcal)": "energy_kcal",
    "Carbohydrates": "carbs_g",
    "Protein (g)": "protein_g",
    "Total Lipid (Fat) (g)": "fat_g",
}

def transform_ingredients(df: pl.DataFrame) -> pl.DataFrame:
    df = df.explode('data').unnest()
    df = df.rename(RENAME_COLS_MAP)
    return df
