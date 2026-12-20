import polars as pl



def extract_recipe(recipe):
    return {
        "Recipe ID": recipe.get("Recipe ID"),
        "Recipe Title": recipe.get("Recipe Title"),
        "Country": recipe.get("Country"),
        "Cuisine": recipe.get("Cuisine"),
        "Servings": recipe.get("Servings"),
        "Calories (KCal)": recipe.get("Calories (KCal)"),
        "Protein (g)": recipe.get("Protein (g)"),
        "Fat (g)": recipe.get("Fat (g)"),
        "Carbohydrates (g)": recipe.get("Carbohydrates (g)"),
        "Cooking Time": recipe.get("Cooking Time"),
        "Preparation Time": recipe.get("Preparation Time"),
        "Dietary Style": recipe.get("Dietary Style"),
        "Source": recipe.get("Source"),
        "Recipe URL": recipe.get("Recipe URL"),
        "PrimaryImage": recipe.get("PrimaryImage"),
        "OtherImages": recipe.get("OtherImages"),
        "filename": recipe.get("filename"),
    }


def extract_ingredients(recipe):
    return recipe.get("ingredients", recipe.get("ingridients", []))

def extract_nutrition(recipe):
    return recipe.get("nutritional_profile", [])


def extract_instructions(recipe):
    return recipe.get("instructions", [])


def extract_temporal_process(recipe):
    return recipe.get("temporal_process", [])


def extract_utensils(recipe):
    return recipe.get("utensils_used", [])


def extract_rating(recipe):
    rating = recipe.get("rating", {})
    if not rating:
        return {
            "overall": None,
            "count": None,
            "str": None
        
        }

    return {
        "overall": rating.get("overall"),
        "count": rating.get("count"),
        "str": rating.get("str")
    }

def extract_all(recipe):
    obj = {
        "recipe": extract_recipe(recipe),
        "ingredients": extract_ingredients(recipe),
        "nutrition": extract_nutrition(recipe),
        "instructions": extract_instructions(recipe),
        "temporal_process": extract_temporal_process(recipe),
        "utensils": extract_utensils(recipe),
        "ratings": extract_rating(recipe)
    }
    # ensure recipe_id is present in all extracted objects
    recipe_id = obj["recipe"].get("Recipe ID")
    if recipe_id is None:
        raise ValueError("Recipe ID is missing in the recipe data.")

    return (recipe_id, obj)
