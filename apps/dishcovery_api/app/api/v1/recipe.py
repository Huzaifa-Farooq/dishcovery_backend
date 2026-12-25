from typing import List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.cache import cached, make_key
from app.core.security import decode_token
from app.db.session import get_db
from app.schemas.recipe import (
    FiltersMetaData,
    PaginatedRecipes,
    RecipeDetail,
    RecipeFilters,
    RecipeSummary,
)
from app.services.recipe import RecipeService

router = APIRouter()

# TTLs in seconds.
TTL_METADATA = 60 * 60 * 24
TTL_SEARCH = 60 * 5
TTL_RECIPE = 60 * 60


def get_recipe_service(db: Session = Depends(get_db)) -> RecipeService:
    return RecipeService(db)


@router.get("/filters_metadata", response_model=FiltersMetaData)
def get_filters_metadata(service: RecipeService = Depends(get_recipe_service)):
    return cached(
        make_key("filters_metadata"),
        TTL_METADATA,
        service.get_filters_metadata,
    )


@router.get("/continents", response_model=List[str])
def get_continents(service: RecipeService = Depends(get_recipe_service)):
    return cached(make_key("continents"), TTL_METADATA, service.get_continents)


@router.get("/regions", response_model=List[str])
def get_regions(service: RecipeService = Depends(get_recipe_service)):
    return cached(make_key("regions"), TTL_METADATA, service.get_regions)


@router.get("/countries", response_model=List[str])
def get_countries(region: Optional[str] = None, service: RecipeService = Depends(get_recipe_service)):
    return cached(
        make_key("countries", region=region),
        TTL_METADATA,
        lambda: service.get_countries(region=region),
    )


@router.get("/cuisines", response_model=List[str])
def get_cuisines(
    continent: Optional[str] = None,
    region: Optional[str] = None,
    service: RecipeService = Depends(get_recipe_service),
):
    return cached(
        make_key("cuisines", continent=continent, region=region),
        TTL_METADATA,
        lambda: service.get_cuisines(continent=continent, region=region),
    )


@router.get("/dietary_styles", response_model=List[str])
def get_dietary_styles(service: RecipeService = Depends(get_recipe_service)):
    return cached(
        make_key("dietary_styles"),
        TTL_METADATA,
        lambda: sorted(service.get_dietary_styles()),
    )

from typing import Annotated, Optional, List
from fastapi import Query
from app.schemas.recipe import RecipeFilters, SortField
def get_recipe_filters(
    recipe_name: Optional[str] = None,
    continent: Optional[str] = None,
    region: Optional[str] = None,
    country: Optional[str] = None,
    cuisine: Optional[str] = None,
    dietary_style: Annotated[Optional[List[str]], Query()] = None,
    min_calories: Optional[float] = None,
    max_calories: Optional[float] = None,
    min_protein: Optional[float] = None,
    max_protein: Optional[float] = None,
    min_fat: Optional[float] = None,
    max_fat: Optional[float] = None,
    min_carb: Optional[float] = None,
    max_carb: Optional[float] = None,
    sort_by: Optional[SortField] = None,
    descending: bool = False,
) -> RecipeFilters:
    return RecipeFilters(
        recipe_name=recipe_name,
        continent=continent,
        region=region,
        country=country,
        cuisine=cuisine,
        dietary_style=dietary_style,
        min_calories=min_calories,
        max_calories=max_calories,
        min_protein=min_protein,
        max_protein=max_protein,
        min_fat=min_fat,
        max_fat=max_fat,
        min_carb=min_carb,
        max_carb=max_carb,
        sort_by=sort_by,
        descending=descending,
    )

@router.get("/search", response_model=PaginatedRecipes)
def search_recipes(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=50),
    filters: RecipeFilters = Depends(),
    service: RecipeService = Depends(get_recipe_service),
):
    key = make_key("search", skip=skip, limit=limit, **filters.model_dump())

    def compute():
        results, total = service.search_recipes(filters, skip=skip, limit=limit)
        return {
            "total": total,
            "items": [
                item.model_dump(mode="json")
                for item in results
            ],
            "skip": skip,
            "limit": limit,
        }

    return cached(key, TTL_SEARCH, compute)


@router.get("/by_id/{recipe_id}", response_model=RecipeDetail)
def get_recipe(recipe_id: int, service: RecipeService = Depends(get_recipe_service)):
    def compute():
        recipe = service.get_recipe_by_id(recipe_id)
        if not recipe:
            return None
        return RecipeDetail.model_validate(recipe).model_dump(mode="json")

    data = cached(make_key("recipe", recipe_id=recipe_id), TTL_RECIPE, compute)
    if data is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return data
