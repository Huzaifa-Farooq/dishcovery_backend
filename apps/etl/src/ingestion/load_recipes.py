import os
import json
from loguru import logger


def load_recipes_from_json(folder_path, limit: int = 10) -> list[dict]:
    all_recipes = []
    for filename in os.listdir(folder_path):
        if filename.endswith(".json"):
            filepath = os.path.join(folder_path, filename)
            with open(filepath, "r", encoding="utf-8") as f:
                try:
                    recipes = json.load(f)[:limit] if limit else json.load(f)
                    logger.info(f"Loaded {len(recipes)} recipes from {filename}.")
                    all_recipes.extend(recipes)
                except json.JSONDecodeError as e:
                    logger.error(f"Error reading {filename}: {e}")

    return all_recipes
