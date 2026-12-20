from pydantic import BaseModel, ConfigDict
from typing import List, Optional, Dict


class FavouriteRecipesList(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    user_id: int
    recipes_ids: List[int] = []
