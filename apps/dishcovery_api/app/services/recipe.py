from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from app.repositories.favourite_recipe import FavouriteRecipeRepository
from app.repositories.recipe import RecipeRepository
from app.schemas.recipe import FiltersMetaData, RecipeDetail, RecipeFilters, RecipeSummary


class RecipeService:
    def __init__(self, db: Session):
        self.repository = RecipeRepository(db)
        self.favourite_repository = FavouriteRecipeRepository(db)

    def _mark_favourites(self, recipes: List[RecipeSummary], user_id: Optional[int]) -> List[RecipeSummary]:
        if not recipes:
            return recipes
        if user_id is None:
            return recipes

        recipe_ids = [recipe.id for recipe in recipes]
        favourite_ids = self.favourite_repository.get_favourite_recipe_ids_for_user(user_id, recipe_ids)
        for recipe in recipes:
            recipe.is_favourite = recipe.id in favourite_ids
        return recipes

    def get_recipe_by_id(self, recipe_id: int, user_id: Optional[int] = None) -> Optional[RecipeDetail]:
        recipe = self.repository.get_by_id(recipe_id)
        if not recipe:
            return None

        result = RecipeDetail.model_validate(recipe)
        if user_id is not None:
            result.is_favourite = self.favourite_repository.is_favourite(user_id, recipe_id)
        else:
            result.is_favourite = False
        return result

    def get_by_country(self, country: str, skip: int = 0, limit: int = 10) -> List[RecipeSummary]:
        recipes = self.repository.get_by_country(country, skip, limit)
        return [RecipeSummary.model_validate(recipe) for recipe in recipes]

    def get_continents(self) -> List[str]:
        return self.repository.get_continents()

    def get_regions(self) -> List[str]:
        return self.repository.get_regions()

    def get_countries(self, region: Optional[str] = None) -> List[str]:
        return self.repository.get_countries(region)

    def get_cuisines(self, continent: Optional[str] = None, region: Optional[str] = None) -> List[str]:
        return self.repository.get_cuisines(continent, region)

    def get_dietary_styles(self) -> List[str]:
        return self.repository.get_dietary_styles()

    def get_filters_metadata(self) -> FiltersMetaData:
        return FiltersMetaData.model_validate(self.repository.get_filters_metadata())

    def get_recipes_count_by_country(self) -> List[tuple]:
        return self.repository.count_by_country()

    def search_recipes(
        self,
        filters: RecipeFilters,
        skip: int = 0,
        limit: int = 10,
        user_id: Optional[int] = None,
    ) -> Tuple[List[RecipeSummary], int]:
        results, total = self.repository.search(filters, skip, limit)
        items = [RecipeSummary.model_validate(recipe) for recipe in results]
        return self._mark_favourites(items, user_id), total
