from sqlalchemy import Column, Integer, String, Float, JSON, Text, Index, ForeignKey
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from app.db.base_class import Base


class FavouriteRecipe(Base):
    __tablename__ = "favourite_recipes"

    id = Column(Integer, primary_key=True, index=True)
    recipe_id = Column(Integer, ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
