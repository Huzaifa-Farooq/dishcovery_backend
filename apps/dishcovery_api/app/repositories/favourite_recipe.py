from typing import List, Set

from sqlalchemy.orm import Session, load_only

from dishcovery_core.models import FavouriteRecipe
from dishcovery_core.models import Recipe
from app.schemas.recipe import RecipeSummary


class FavouriteRecipeRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_favourite_recipes_by_user_id(self, user_id: int, skip: int, limit: int) -> List[Recipe]:
        summary_columns = [getattr(Recipes, name) for name in RecipeSummary.model_fields]
        return (
            self.db.query(Recipe)
            .options(load_only(*summary_columns))
            .join(FavouriteRecipe, FavouriteRecipe.recipe_id == Recipe.id)
            .filter(FavouriteRecipe.user_id == user_id)
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_favourite_recipe_ids_for_user(self, user_id: int, recipe_ids: List[int]) -> Set[int]:
        if not recipe_ids:
            return set()

        rows = (
            self.db.query(FavouriteRecipe.recipe_id)
            .filter(
                FavouriteRecipe.user_id == user_id,
                FavouriteRecipe.recipe_id.in_(recipe_ids),
            )
            .all()
        )
        return {row[0] for row in rows}

    def is_favourite(self, user_id: int, recipe_id: int) -> bool:
        return (
            self.db.query(FavouriteRecipe.id)
            .filter(
                FavouriteRecipe.user_id == user_id,
                FavouriteRecipe.recipe_id == recipe_id,
            )
            .first()
            is not None
        )

    def add_favourite_recipe(self, user_id: int, recipe_id: int) -> FavouriteRecipe:
        favourite_recipe = FavouriteRecipe(user_id=user_id, recipe_id=recipe_id)
        self.db.add(favourite_recipe)
        self.db.commit()
        self.db.refresh(favourite_recipe)
        return favourite_recipe

    def remove_favourite_recipe(self, user_id: int, recipe_id: int) -> bool:
        favourite_recipe = (
            self.db.query(FavouriteRecipe)
            .filter(
                FavouriteRecipe.user_id == user_id,
                FavouriteRecipe.recipe_id == recipe_id,
            )
            .first()
        )
        if not favourite_recipe:
            return False
        self.db.delete(favourite_recipe)
        self.db.commit()
        return True

    