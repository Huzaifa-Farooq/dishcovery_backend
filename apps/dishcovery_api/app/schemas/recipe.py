from typing import Dict, List, Literal, Optional
from typing import List, Optional, Dict
from pydantic import BaseModel, ConfigDict, field_validator


class ORMModel(BaseModel):
    """Base for every schema that is filled from SQLAlchemy objects."""
    model_config = ConfigDict(from_attributes=True)

class RatingSummary(ORMModel):
    total_ratings: Optional[int] = None
    average_rating: Optional[float] = None


class Nutrient(ORMModel):
    nutrient: str
    quantity: Optional[float] = None


class TemporalProcess(ORMModel):
    step_no: int
    stage: str
    description: str


class Ingredient(ORMModel):
    ingredient_no: int
    ingredient_name: str
    quantity: Optional[float] = None
    unit: Optional[str] = None
    state: Optional[str] = None
    energy_kcal: Optional[float] = None
    carbs_g: Optional[float] = None
    protein_g: Optional[float] = None
    fat_g: Optional[float] = None


class InstructionStep(ORMModel):
    step_no: int
    text: str


class RecipeBase(ORMModel):
    recipe_id: int
    recipe_name: str
    continent: Optional[str] = None
    region: Optional[str] = None
    country: Optional[str] = None
    cuisine: Optional[str] = None
    dietary_style: Optional[List[str]] = None
    primary_image: Optional[str] = None

    preparation_time_minutes: Optional[int] = None
    cooking_time_minutes: Optional[int] = None

    serving_quantity_min: Optional[int] = None
    serving_quantity_max: Optional[int] = None
    serving_unit: Optional[str] = None

    # Whole-recipe totals, not per serving
    calories_total: Optional[float] = None
    protein_g_total: Optional[float] = None
    fat_g_total: Optional[float] = None
    carbs_g_total: Optional[float] = None

    rating: Optional[RatingSummary] = None  
    is_favourite: bool = False


class RecipeSummary(RecipeBase):
    pass


# Full schema (for detail pages / API response)
class RecipeDetail(RecipeBase):
    ingredients: List[Ingredient] = []
    instructions: List[InstructionStep] = []
    nutrition: List[Nutrient] = []
    temporal_process: List[TemporalProcess] = []
    utensils: List[str] = []

    source: Optional[str] = None
    recipedb_url: Optional[str] = None
    other_images: Optional[List[str]] = None

    @field_validator("utensils", mode="before")
    @classmethod
    def _utensil_names(cls, value):
        # Utensil rows -> plain names
        return [getattr(u, "utensil_name", u) for u in value or []]


class PaginatedRecipes(BaseModel):
    items: List[RecipeSummary]
    total: int
    skip: int
    limit: int


SortField = Literal[
    "recipe_name",
    "calories_total",
    "protein_g_total",
    "fat_g_total",
    "carbs_g_total",
    "cooking_time_minutes",
    "preparation_time_minutes",
]

class RecipeFilters(BaseModel):
    recipe_name: Optional[str] = None
    continent: Optional[str] = None
    region: Optional[str] = None
    country: Optional[str] = None
    cuisine: Optional[str] = None
    dietary_style: Optional[str] = None
    min_calories: Optional[float] = None
    max_calories: Optional[float] = None
    min_protein: Optional[float] = None
    max_protein: Optional[float] = None
    min_fat: Optional[float] = None
    max_fat: Optional[float] = None
    min_carb: Optional[float] = None
    max_carb: Optional[float] = None
    sort_by: Optional[SortField] = None
    descending: bool = False

    @property
    def dietary_style_list(self) -> Optional[List[str]]:
        if self.dietary_style:
            return [s.strip() for s in self.dietary_style.split(",")]
        return None


class FiltersMetaData(BaseModel):
    # continent -> region -> [countries]
    regions: Dict[str, Dict[str, List[str]]]
    dietary_styles: List[str]
