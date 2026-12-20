from sqlalchemy import ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from dishcovery_core.db.base_class import Base


class FavouriteRecipe(Base):
    __tablename__ = "favourite_recipes"

    __table_args__ = (
        UniqueConstraint("user_id", "recipe_id", name="uq_user_favourite_recipe"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    recipe_id: Mapped[int] = mapped_column(
        ForeignKey("recipes.recipe_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )