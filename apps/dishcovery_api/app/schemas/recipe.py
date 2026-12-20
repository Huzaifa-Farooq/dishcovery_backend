from pydantic import BaseModel, ConfigDict
from typing import List, Optional, Dict


class Nutrient(BaseModel):
    nutrient: str
    quantity: float | None


class TemporalProcess(BaseModel):
    stage: str
    process_number: int
    description: str


class Ingredient(BaseModel):
    ingredient: str
    quantity: Optional[str] = None
    unit: Optional[str] = None
    state: Optional[str] = None
    energy_kcal: Optional[float] = None
    carbohydrates: Optional[float] = None
    protein_g: Optional[float] = None
    total_lipid_fat_g: Optional[float] = None


class RecipeBase(BaseModel):
    id: int
    recipe_id: Optional[str] = None
    title: str
    cuisine_group: Optional[str] = None
    cuisine_subregion: Optional[str] = None
    cuisine_country: Optional[str] = None
    description: Optional[str] = None

    cooking_time: Optional[str] = None
    preparation_time: Optional[str] = None

    servings: Optional[str] = None
    rating_overall: Optional[float] = 0.0
    rating_count: Optional[int] = 0

    # Nutrition (flattened: only key numbers)
    calories: Optional[float] = None
    protein: Optional[float] = None
    fat: Optional[float] = None
    carbohydrates: Optional[float] = None
    is_favourite: bool = False


# Full schema (for detail pages / API response)
class RecipeDetail(RecipeBase):
    utensils_used: Optional[List[str]] = None
    dietary_style: Optional[str] = None
    nutritional_profile: Optional[List[Nutrient]] = None
    temporal_process: Optional[List[TemporalProcess]] = None    
    ingredients: List[Ingredient] = []
    instructions: Optional[List[str]] = None

    source: Optional[str] = None
    primary_image: Optional[str] = None
    other_images: Optional[List[str]] = None

    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True,
        json_encoders={
            Ingredient: lambda v: v.model_dump(),
            Nutrient: lambda v: v.model_dump(),
            TemporalProcess: lambda v: v.model_dump(),
        }
            
    )


class RecipeSummary(RecipeBase):
    id: int

    dietary_style: Optional[str] = None
    primary_image: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class PaginatedRecipes(BaseModel):
    items: List[RecipeSummary]
    total: int
    skip: int
    limit: int


class RecipeFilters(BaseModel):
    title: Optional[str] = None
    cuisine: Optional[str] = None
    cuisine_group: Optional[str] = None
    cuisine_subregion: Optional[str] = None
    cuisine_country: Optional[str] = None
    dietary_style: Optional[str] = None
    min_calories: Optional[float] = None
    max_calories: Optional[float] = None
    min_protein: Optional[float] = None
    max_protein: Optional[float] = None
    min_fat: Optional[float] = None
    max_fat: Optional[float] = None
    min_carb: Optional[float] = None
    max_carb: Optional[float] = None
    sort_by: Optional[str] = None
    descending: Optional[bool] = False


class FiltersMetaData(BaseModel):
    regions: Dict[str, Dict[str, List[str]]]
    dietary_styles: List[str]
