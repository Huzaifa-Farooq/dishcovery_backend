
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

from dishcovery_core.db.base_class import Base
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship



class Recipe(Base):
    __tablename__ = "recipes"

    recipe_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    recipe_name: Mapped[str] = mapped_column(String(255), nullable=False)
    country: Mapped[str | None] = mapped_column(String(100))
    cuisine: Mapped[str | None] = mapped_column(String(100))
    region: Mapped[str | None] = mapped_column(String(100))
    continent: Mapped[str | None] = mapped_column(String(100))
    dietary_style: Mapped[str | None] = mapped_column(String(100))
    source: Mapped[str | None] = mapped_column(Text)
    recipedb_url: Mapped[str | None] = mapped_column(Text)
    primary_image: Mapped[str | None] = mapped_column(Text)
    other_images: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    filename: Mapped[str] = mapped_column(String(255), nullable=False)

    calories_total: Mapped[float | None] = mapped_column(Float)
    protein_g_total: Mapped[float | None] = mapped_column(Float)
    fat_g_total: Mapped[float | None] = mapped_column(Float)
    carbs_g_total: Mapped[float | None] = mapped_column(Float)

    preparation_time_minutes: Mapped[int | None] = mapped_column(Integer)
    cooking_time_minutes: Mapped[int | None] = mapped_column(Integer)

    serving_quantity_min: Mapped[int | None] = mapped_column(Integer)
    serving_quantity_max: Mapped[int | None] = mapped_column(Integer)
    serving_unit: Mapped[str | None] = mapped_column(String(50))

    ingredients: Mapped[list["Ingredient"]] = relationship(
        back_populates="recipe",
        cascade="all, delete-orphan",
    )
    instructions: Mapped[list["Instruction"]] = relationship(
        back_populates="recipe",
        cascade="all, delete-orphan",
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
    )
    utensils: Mapped[list["Utensil"]] = relationship(
        back_populates="recipe",
        cascade="all, delete-orphan",
    )


class Ingredient(Base):
    __tablename__ = "ingredients"

    ingredient_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.recipe_id"), nullable=False)
    ingredient_name: Mapped[str] = mapped_column(String(255), nullable=False)
    quantity: Mapped[float | None] = mapped_column(Float)
    unit: Mapped[str | None] = mapped_column(String(50))
    state: Mapped[str | None] = mapped_column(String(100))
    energy_kcal: Mapped[float | None] = mapped_column(Float)
    carbs_g: Mapped[float | None] = mapped_column(Float)
    protein_g: Mapped[float | None] = mapped_column(Float)
    fat_g: Mapped[float | None] = mapped_column(Float)

    recipe: Mapped["Recipe"] = relationship(back_populates="ingredients")

    __table_args__ = (
        UniqueConstraint("recipe_id", "ingredient_name", name="uq_recipe_ingredient"),
    )


class Instruction(Base):
    __tablename__ = "instructions"

    instruction_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.recipe_id"), nullable=False)

    step_no: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)

    recipe: Mapped["Recipe"] = relationship(back_populates="instructions")

    __table_args__ = (
        UniqueConstraint("recipe_id", "step_no", name="uq_recipe_instruction"),
        
    )


class Nutrition(Base):
    __tablename__ = "nutrition"

    nutrition_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.recipe_id"), nullable=False)
    nutrient: Mapped[str] = mapped_column(String(100), nullable=False)
    quantity: Mapped[float | None] = mapped_column(Float)

    recipe: Mapped["Recipe"] = relationship(back_populates="nutrition")

    __table_args__ = (
        UniqueConstraint("recipe_id", "nutrient", name="uq_recipe_nutrient"),
    )


class Rating(Base):
    __tablename__ = "ratings"

    rating_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recipe_id: Mapped[int] = mapped_column(
        ForeignKey("recipes.recipe_id"),
        nullable=False,
        unique=True,
    )
    total_ratings: Mapped[int | None] = mapped_column(Integer)
    average_rating: Mapped[float | None] = mapped_column(Float)
    rating_str: Mapped[str | None] = mapped_column(String(100))

    recipe: Mapped["Recipe"] = relationship(back_populates="rating")


class TemporalProcess(Base):
    __tablename__ = "temporal_process"

    temporal_process_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.recipe_id"), nullable=False)
    step_no: Mapped[int] = mapped_column(Integer, nullable=False)
    stage: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    recipe: Mapped["Recipe"] = relationship(back_populates="temporal_process")

    __table_args__ = (
        UniqueConstraint("recipe_id", "step_no", name="uq_recipe_temporal_process"),
    )


class Utensil(Base):
    __tablename__ = "utensils"

    utensil_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.recipe_id"), nullable=False)
    utensil_name: Mapped[str] = mapped_column(String(255), nullable=False)

    recipe: Mapped["Recipe"] = relationship(back_populates="utensils")

    __table_args__ = (
        UniqueConstraint("recipe_id", "utensil_name", name="uq_recipe_utensil"),
    )
