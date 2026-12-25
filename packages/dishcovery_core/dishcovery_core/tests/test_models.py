"""
Tests schema rules that keep the ETL and the API in agreement.
These tests use SQLAlchemy's metadata, so they don't need database.
"""
import pytest
from sqlalchemy import UniqueConstraint

from dishcovery_core.db.base_class import Base
from dishcovery_core.models import Nutrition, Recipe

# The tables the ETL pipeline writes with upserts
ETL_MODELS = [
    "Recipe", "Ingredient", "Instruction", "Nutrition",
    "Rating", "TemporalProcess", "Utensil",
]


def mapped_classes():
    return {
        # class_name: class_object
        mapper.class_.__name__: mapper.class_ 
        for mapper in Base.registry.mappers
    }


@pytest.mark.parametrize("name", ETL_MODELS)
def test_every_etl_model_declares_upsert_keys(name):
    model = mapped_classes()[name]
    assert getattr(model, "upsert_keys", None), f"{name} must declare upsert_keys"


@pytest.mark.parametrize("name", ETL_MODELS)
def test_upsert_keys_match_the_primary_key_or_a_unique_constraint(name):
    """ON CONFLICT only works if the keys match a real unique constraint."""
    model = mapped_classes()[name]
    table = model.__table__
    keys = set(model.upsert_keys)

    primary_key = {column.name for column in table.primary_key.columns}
    unique_sets = [
        {column.name for column in constraint.columns}
        for constraint in table.constraints
        if isinstance(constraint, UniqueConstraint)
    ]

    assert keys == primary_key or keys in unique_sets, (
        f"{name}.upsert_keys={sorted(keys)} matches neither the primary key "
        f"{primary_key} nor any unique constraint {unique_sets}"
    )


def test_rows_that_belong_to_a_recipe_are_deleted_with_it():
    """Every foreign key pointing at the recipe table must cascade on delete."""
    for table in Base.metadata.tables.values():
        for foreign_key in table.foreign_keys:
            if foreign_key.column.table is Recipe.__table__:
                assert foreign_key.ondelete == "CASCADE", (
                    f"{table.name}.{foreign_key.parent.name} should be ON DELETE CASCADE"
                )
