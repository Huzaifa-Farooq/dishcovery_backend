from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from app.repositories.favourite_recipe import FavouriteRecipeRepository
from app.repositories.recipe import RecipeRepository
from app.schemas.recipe import FiltersMetaData, RecipeDetail, RecipeFilters, RecipeSummary


class FavouriteRecipeService:
    def __init__(self, db: Session):
        self.favourite_repository = FavouriteRecipeRepository(db)
        self.recipe_repository = RecipeRepository(db)

    def toggle_favourite(self, recipe_id: int, is_favourite: bool = False) -> bool:
        if is_favourite:
            return self.favourite_repository.remove_favourite_recipe(recipe_id)
        else:
            return self.favourite_repository.add_favourite_recipe(recipe_id)

    def list_favourite_recipes(self, user_id: int, skip: int = 0, limit: int = 10):
        recipes = self.favourite_repository.get_favourite_recipes_by_user_id(
            user_id=user_id, skip=skip, limit=limit
        )
        results = [RecipeSummary.model_validate(recipe) for recipe in recipes]
        return (results, len(results))
