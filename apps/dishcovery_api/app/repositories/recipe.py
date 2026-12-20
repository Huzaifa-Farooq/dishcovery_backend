from typing import List, Optional, Tuple

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload, load_only, selectinload

from dishcovery_core.models import Rating, Recipe
from app.schemas.recipe import RecipeFilters, RecipeSummary


_COLUMN_NAMES = set(Recipe.__table__.columns.keys())   # module level, above the class


def _summary_options():
    columns = [
        getattr(Recipe, name)
        for name in RecipeSummary.model_fields
        if name in _COLUMN_NAMES
    ]
    return (
        load_only(*columns),
        joinedload(Recipe.rating).load_only(Rating.total_ratings, Rating.average_rating),
    )

class RecipeRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, recipe_id: int) -> Optional[Recipe]:
        return self.db.query(Recipe).filter(Recipe.recipe_id == recipe_id).first()

    def get_by_country(self, country: str, skip: int = 0, limit: int = 10) -> List[Recipe]:
        return (
            self.db.query(Recipe)
            .options(*_summary_options())
            .filter(Recipe.country == country)
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_continents(self) -> List[str]:
        rows = self.db.query(Recipe.continent).distinct().all()
        return sorted(row[0] for row in rows if row[0])

    def get_regions(self) -> List[str]:
        rows = self.db.query(Recipe.region).distinct().all()
        return sorted(row[0] for row in rows if row[0])

    def get_countries(self, region: Optional[str] = None) -> List[str]:
        query = self.db.query(Recipe.country).distinct()
        if region:
            query = query.filter(Recipe.country == region)
        return [row[0] for row in query.all() if row[0]]

    def get_cuisines(self, continent: Optional[str] = None, region: Optional[str] = None):
        query = self.db.query(Recipe.cuisine).distinct()
        if continent:
            query = query.filter(Recipe.continent == continent)
        if region:
            query = query.filter(Recipe.region == region)

        return [row[0] for row in query.all() if row[0]]

    def get_dietary_styles(self) -> List[str]:
        rows = self.db.query(Recipe.dietary_style).distinct().all()
        styles = {
            style.strip()
            for row in rows
            if row[0]
            for value in row[0].split(",")
            for style in [value.strip()]
            if style
        }
        return sorted(styles)

    def get_regions_and_countries(self) -> dict:
        rows = (
            self.db.query(Recipe.continent, Recipe.region, Recipe.country)
            .distinct()
            .all()
        )
        tree: dict[str, dict[str, list[str]]] = {}
        for continent, region, country in rows:
            if not continent:
                continue
            bucket = tree.setdefault(continent, {}).setdefault(region or continent, [])
            if country and country not in bucket:
                bucket.append(country)
        
        return {
            continent: {
                region: sorted(countries) 
                for region, countries in sorted(regions.items())
            }
            for continent, regions in sorted(tree.items())
        }

    def get_filters_metadata(self) -> dict:
        return {
            "regions": self.get_regions_and_countries(),
            "dietary_styles": self.get_dietary_styles(),
        }

    def count_by_country(self) -> List[Tuple[str, int]]:
        return (
            self.db.query(Recipe.country, func.count(Recipe.recipe_id))
            .group_by(Recipe.country)
            .all()
        )

    def search(self, filters: RecipeFilters, skip: int = 0, limit: int = 10) -> Tuple[List[RecipeSummary], int]:
        query = self.db.query(Recipe).options(*_summary_options())

        if filters.recipe_name:
            query = query.filter(Recipe.recipe_name.ilike(f"%{filters.recipe_name}%"))
        if filters.continent:
            query = query.filter(Recipe.continent == filters.continent)
        if filters.region:
            query = query.filter(Recipe.region == filters.region)
        if filters.country:
            query = query.filter(Recipe.country == filters.country)
        if filters.dietary_style:
            query = query.filter(Recipe.dietary_style.ilike(f"%{filters.dietary_style}%"))

        for column, low, high in (
            (Recipe.calories_total, filters.min_calories, filters.max_calories),
            (Recipe.protein_g_total, filters.min_protein, filters.max_protein),
            (Recipe.fat_g_total, filters.min_fat, filters.max_fat),
            (Recipe.carbs_g_total, filters.min_carb, filters.max_carb),
        ):
            if low is not None:
                query = query.filter(column >= low)
            if high is not None:
                query = query.filter(column <= high)

        if filters.sort_by:
            column = getattr(Recipe, filters.sort_by)
            ordering = column.desc().nulls_last() if filters.descending else column.asc().nulls_last()
            query = query.order_by(ordering, Recipe.recipe_id)
        else:
            query = query.order_by(Recipe.recipe_id)

        total = query.count()
        results = query.offset(skip).limit(limit).all()
        return results, total
