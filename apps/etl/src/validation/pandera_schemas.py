import pandera.polars as pa
import polars as pl


class IngredientSchema(pa.DataFrameModel):
    recipe_id: int = pa.Field(ge=1)
    ingredient_no: int = pa.Field(ge=1)
    ingredient_name: str
    quantity: float = pa.Field(ge=0, nullable=True)
    unit: str = pa.Field(nullable=True)
    state: str = pa.Field(nullable=True)
    energy_kcal: float = pa.Field(ge=0, nullable=True)
    carbs_g: float = pa.Field(ge=0, nullable=True)
    protein_g: float = pa.Field(ge=0, nullable=True)
    fat_g: float = pa.Field(ge=0, nullable=True)


class InstructionsSchema(pa.DataFrameModel):
    recipe_id: int = pa.Field(ge=1)
    step_no: int = pa.Field(ge=1)
    text: str


class NutritionSchema(pa.DataFrameModel):
    recipe_id: int = pa.Field(ge=1)
    nutrient: str
    quantity: float = pa.Field(ge=0, nullable=True)


class RatingSchema(pa.DataFrameModel):
    recipe_id: int = pa.Field(ge=1)
    total_ratings: int = pa.Field(ge=0, nullable=True)
    average_rating: float = pa.Field(ge=0, le=5, nullable=True)
    rating_str: str = pa.Field(nullable=True)


class RecipeSchema(pa.DataFrameModel):
    recipe_id: int = pa.Field(ge=1, unique=True)
    recipe_name: str = pa.Field(nullable=False)
    country: str = pa.Field(nullable=True)
    cuisine: str = pa.Field(nullable=True)
    region: str = pa.Field(nullable=True)
    continent: str = pa.Field(nullable=True)
    dietary_style: list[str] = pa.Field(nullable=True)
    source: str = pa.Field(nullable=True)
    recipedb_url: str = pa.Field(nullable=True)
    primary_image: str = pa.Field(nullable=True)
    other_images: list[str] = pa.Field(nullable=True)
    calories_total: float = pa.Field(ge=0, nullable=True)
    protein_g_total: float = pa.Field(ge=0, nullable=True)
    fat_g_total: float = pa.Field(ge=0, nullable=True)
    carbs_g_total: float = pa.Field(ge=0, nullable=True)
    preparation_time_minutes: int = pa.Field(ge=0, nullable=True)
    cooking_time_minutes: int = pa.Field(ge=0, nullable=True)
    serving_quantity_min: float = pa.Field(ge=0, nullable=True)
    serving_quantity_max: float = pa.Field(ge=0, nullable=True)
    serving_unit: str = pa.Field(nullable=True)

    @pa.dataframe_check
    def valid_serving_range(cls, data: pa.PolarsData) -> pl.LazyFrame:
        lf = data.lazyframe
        # either both are null or serving_quantity_min <= serving_quantity_max
        return lf.select(
                (
                    pl.col("serving_quantity_min").is_null()
                    | pl.col("serving_quantity_max").is_null()
                    | (
                        pl.col("serving_quantity_min")
                        <= pl.col("serving_quantity_max")
                    )
                )
            )

    @pa.dataframe_check
    def valid_serving_unit(cls, data: pl.DataFrame):
        lf = data.lazyframe
        # if unit is available, serving_quantity_min and serving_quantity_max must be available
        return lf.select(
            pl.col("serving_unit").is_null()
            | (
                pl.col("serving_quantity_min").is_not_null()
                & pl.col("serving_quantity_max").is_not_null()
            )
        )


class TemporalProcessSchema(pa.DataFrameModel):
    recipe_id: int = pa.Field(ge=1)
    step_no: int = pa.Field(ge=1)
    stage: str
    description: str


class UtensilSchema(pa.DataFrameModel):
    recipe_id: int = pa.Field(ge=1)
    utensil_name: str
