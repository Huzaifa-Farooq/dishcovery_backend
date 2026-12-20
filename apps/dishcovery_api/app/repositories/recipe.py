from typing import List, Optional, Tuple

from sqlalchemy import func
from sqlalchemy.orm import Session, load_only

from dishcovery_core.models import Recipe
from app.schemas.recipe import RecipeFilters, RecipeSummary


class RecipeRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, recipe_id: int) -> Optional[Recipe]:
        return self.db.query(Recipe).filter(Recipe.id == recipe_id).first()

    def get_by_country(self, country: str, skip: int = 0, limit: int = 10) -> List[Recipe]:
        return (
            self.db.query(Recipe)
            .filter(Recipe.cuisine_country == country)
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_regions(self) -> List[str]:
        result = self.db.query(Recipe.cuisine_group).distinct().all()
        return [row[0] for row in result if row[0]]

    def get_subregions(self) -> List[str]:
        result = self.db.query(Recipe.cuisine_subregion).distinct().all()
        return [row[0] for row in result if row[0]]

    def get_countries(self, region: Optional[str] = None) -> List[str]:
        query = self.db.query(Recipe.cuisine_country).distinct()
        if region:
            query = query.filter(Recipe.cuisine_subregion == region)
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
        regions = [row[0] for row in self.db.query(Recipe.cuisine_group).distinct().all() if row[0]]
        region_country_map = {}

        for region_name in sorted(set(regions)):
            region_country_map[region_name] = {}
            sub_regions = [
                row[0]
                for row in self.db.query(Recipe.cuisine_subregion)
                .filter(Recipe.cuisine_group == region_name)
                .distinct()
                .all()
                if row[0]
            ]

            if not sub_regions:
                region_country_map[region_name][region_name] = [
                    row[0]
                    for row in self.db.query(Recipe.cuisine_country)
                    .filter(Recipe.cuisine_group == region_name)
                    .distinct()
                    .all()
                    if row[0]
                ]
            else:
                for sub_region in sorted(set(sub_regions)):
                    countries = [
                        row[0]
                        for row in self.db.query(Recipe.cuisine_country)
                        .filter(Recipe.cuisine_subregion == sub_region)
                        .distinct()
                        .all()
                        if row[0]
                    ]
                    region_country_map[region_name][sub_region] = countries

        return region_country_map

    def get_filters_metadata(self) -> dict:
        return {
            "regions": self.get_regions_and_countries(),
            "dietary_styles": self.get_dietary_styles(),
        }

    def count_by_country(self) -> List[Tuple[str, int]]:
        return (
            self.db.query(Recipe.cuisine_country, func.count(Recipe.id))
            .group_by(Recipe.cuisine_country)
            .all()
        )

    def search(self, filters: RecipeFilters, skip: int = 0, limit: int = 10) -> Tuple[List[RecipeSummary], int]:
        summary_columns = [getattr(Recipe, name) for name in RecipeSummary.model_fields]
        query = self.db.query(Recipe).options(load_only(*summary_columns))

        if filters.title:
            query = query.filter(Recipe.title.ilike(f"%{filters.title}%"))
        if filters.cuisine_group:
            query = query.filter(Recipe.cuisine_group == filters.cuisine_group)
        if filters.cuisine_subregion:
            query = query.filter(Recipe.cuisine_subregion == filters.cuisine_subregion)
        if filters.cuisine_country:
            query = query.filter(Recipe.cuisine_country == filters.cuisine_country)
        if filters.dietary_style:
            query = query.filter(Recipe.dietary_style.ilike(f"%{filters.dietary_style}%"))

        if filters.min_calories is not None:
            query = query.filter(Recipe.calories >= filters.min_calories)
        if filters.max_calories is not None:
            query = query.filter(Recipe.calories <= filters.max_calories)
        if filters.min_protein is not None:
            query = query.filter(Recipe.protein >= filters.min_protein)
        if filters.max_protein is not None:
            query = query.filter(Recipe.protein <= filters.max_protein)
        if filters.min_fat is not None:
            query = query.filter(Recipe.fat >= filters.min_fat)
        if filters.max_fat is not None:
            query = query.filter(Recipe.fat <= filters.max_fat)
        if filters.min_carb is not None:
            query = query.filter(Recipe.carbohydrates >= filters.min_carb)
        if filters.max_carb is not None:
            query = query.filter(Recipe.carbohydrates <= filters.max_carb)

        if filters.sort_by:
            column = getattr(Recipe, filters.sort_by, None)
            if column is not None:
                query = query.order_by(column.desc() if filters.descending else column.asc())

        total = query.count()
        results = query.offset(skip).limit(limit).all()
        return results, total
