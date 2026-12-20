from typing import List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.cache import cached, make_key
from app.core.security import decode_token
from app.db.session import get_db
from app.schemas.recipe import (
    PaginatedRecipes,
    RecipeDetail,
    RecipeFilters,
    RecipeSummary,
)
from app.services.favourite_recipe import FavouriteRecipeService

router = APIRouter()


def get_favourite_recipe_service(db: Session = Depends(get_db)) -> FavouriteRecipeService:
    return FavouriteRecipeService(db)


@router.get("/favourites", response_model=PaginatedRecipes)
def get_favourite_recipes(
    user_id: int = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=50),
    service = Depends(get_favourite_recipe_service)
):
    results, total = service.list_favourite_recipes(user_id=user_id, skip=skip, limit=limit)
    return {
        "total": total,
        "items": [
            item.model_dump(mode="json")
            for item in results
        ],
        "skip": skip,
        "limit": limit,
    }
