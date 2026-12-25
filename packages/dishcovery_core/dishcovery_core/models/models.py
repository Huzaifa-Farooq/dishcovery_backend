
from sqlalchemy import (
    Integer,
    String,
    Float,
    Text,
    ForeignKey,
    CheckConstraint,
    UniqueConstraint
)
from sqlalchemy.dialects.postgresql import ARRAY

from typing import ClassVar, Optional

from dishcovery_core.db.base_class import Base
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship



class Recipe(Base):
    __tablename__ = "recipes"

    upsert_keys: ClassVar[tuple[str, ...]] = ("recipe_id",)

    recipe_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    recipe_name: Mapped[str] = mapped_column(String(255), nullable=False)
    country: Mapped[str | None] = mapped_column(String(100))
    cuisine: Mapped[str | None] = mapped_column(String(100))
    region: Mapped[str | None] = mapped_column(String(100))
    continent: Mapped[str | None] = mapped_column(String(100))
    dietary_style: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    source: Mapped[str | None] = mapped_column(Text)
    recipedb_url: Mapped[str | None] = mapped_column(Text)
    primary_image: Mapped[str | None] = mapped_column(Text)
    other_images: Mapped[list[str] | None] = mapped_column(ARRAY(Text))

    calories_total: Mapped[float | None] = mapped_column(Float)
    protein_g_total: Mapped[float | None] = mapped_column(Float)
    fat_g_total: Mapped[float | None] = mapped_column(Float)
    carbs_g_total: Mapped[float | None] = mapped_column(Float)

    preparation_time_minutes: Mapped[int | None] = mapped_column(Integer)
    cooking_time_minutes: Mapped[int | None] = mapped_column(Integer)

    serving_quantity_min: Mapped[float | None] = mapped_column(Float)
    serving_quantity_max: Mapped[float | None] = mapped_column(Float)
    serving_unit: Mapped[str | None] = mapped_column(String(50))

    ingredients: Mapped[list["Ingredient"]] = relationship(
        back_populates="recipe",
        cascade="all, delete-orphan",
        order_by="Ingredient.ingredient_no"
    )
    instructions: Mapped[list["Instruction"]] = relationship(
        back_populates="recipe",
        cascade="all, delete-orphan",
        order_by="Instruction.step_no"
    )
    nutrition: Mapped[list["Nutrition"]] = relationship(
        back_populates="recipe",
        cascade="all, delete-orphan",
    )
    rating: Mapped["Rating"] = relationship(
        back_populates="recipe",
        cascade="all, delete-orphan",
        uselist=False,
    )
    temporal_process: Mapped[list["TemporalProcess"]] = relationship(
        back_populates="recipe",
        cascade="all, delete-orphan",
        order_by="TemporalProcess.step_no"
    )
    utensils: Mapped[list["Utensil"]] = relationship(
        back_populates="recipe",
        cascade="all, delete-orphan",
    )


class Ingredient(Base):
    __tablename__ = "ingredients"

    upsert_keys: ClassVar[tuple[str, ...]] = ("recipe_id", "ingredient_no")
    __table_args__ = (
        UniqueConstraint(*upsert_keys, name="uq_recipe_ingredient_no"),
    )

    ingredient_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recipe_id: Mapped[int] = mapped_column(
        ForeignKey("recipes.recipe_id", ondelete="CASCADE"), nullable=False)
    ingredient_no: Mapped[int] = mapped_column(Integer, nullable=False)
    ingredient_name: Mapped[str] = mapped_column(String(255), nullable=False)
    quantity: Mapped[float | None] = mapped_column(Float)
    unit: Mapped[str | None] = mapped_column(String(50))
    state: Mapped[str | None] = mapped_column(String(100))
    energy_kcal: Mapped[float | None] = mapped_column(Float)
    carbs_g: Mapped[float | None] = mapped_column(Float)
    protein_g: Mapped[float | None] = mapped_column(Float)
    fat_g: Mapped[float | None] = mapped_column(Float)

    recipe: Mapped["Recipe"] = relationship(back_populates="ingredients")


class Instruction(Base):
    __tablename__ = "instructions"

    upsert_keys: ClassVar[tuple[str, ...]] = ("recipe_id", "step_no")
    __table_args__ = (
        UniqueConstraint(*upsert_keys, name="uq_recipe_instruction"),
    )

    instruction_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recipe_id: Mapped[int] = mapped_column(
        ForeignKey("recipes.recipe_id", ondelete="CASCADE"), nullable=False)

    step_no: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)

    recipe: Mapped["Recipe"] = relationship(back_populates="instructions")


class Nutrition(Base):
    __tablename__ = "nutrition"

    upsert_keys: ClassVar[tuple[str, ...]] = ("recipe_id", "nutrient")
    __table_args__ = (
        UniqueConstraint(*upsert_keys, name="uq_recipe_nutrient"),
    )
    
    nutrition_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recipe_id: Mapped[int] = mapped_column(
        ForeignKey("recipes.recipe_id", ondelete="CASCADE"), nullable=False)
    nutrient: Mapped[str] = mapped_column(String(100), nullable=False)
    quantity: Mapped[float | None] = mapped_column(Float)

    recipe: Mapped["Recipe"] = relationship(back_populates="nutrition")


class Rating(Base):
    __tablename__ = "ratings"

    upsert_keys: ClassVar[tuple[str, ...]] = ("recipe_id",)
    __table_args__ = (
        UniqueConstraint(*upsert_keys, name="uq_recipe_rating"),
    )

    rating_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recipe_id: Mapped[int] = mapped_column(
        ForeignKey("recipes.recipe_id", ondelete="CASCADE"),
        nullable=False,
    )
    total_ratings: Mapped[int | None] = mapped_column(Integer)
    average_rating: Mapped[float | None] = mapped_column(Float)
    rating_str: Mapped[str | None] = mapped_column(String(100))

    recipe: Mapped["Recipe"] = relationship(back_populates="rating")


class TemporalProcess(Base):
    __tablename__ = "temporal_process"

    upsert_keys: ClassVar[tuple[str, ...]] = ("recipe_id", "step_no")
    __table_args__ = (
        UniqueConstraint(*upsert_keys, name="uq_recipe_temporal_process"),
    )

    temporal_process_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recipe_id: Mapped[int] = mapped_column(
        ForeignKey("recipes.recipe_id", ondelete="CASCADE"), nullable=False)
    step_no: Mapped[int] = mapped_column(Integer, nullable=False)
    stage: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    recipe: Mapped["Recipe"] = relationship(back_populates="temporal_process")


class Utensil(Base):
    __tablename__ = "utensils"

    upsert_keys: ClassVar[tuple[str, ...]] = ("recipe_id", "utensil_name")
    __table_args__ = (
        UniqueConstraint(*upsert_keys, name="uq_recipe_utensil"),
    )

    utensil_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recipe_id: Mapped[int] = mapped_column(
        ForeignKey("recipes.recipe_id", ondelete="CASCADE"), nullable=False)
    utensil_name: Mapped[str] = mapped_column(String(255), nullable=False)

    recipe: Mapped["Recipe"] = relationship(back_populates="utensils")
