import json
import os
from sqlalchemy.orm import Session
from app.db.session import SessionLocal, engine
from dishcovery_core.models.recipe import Recipe
from dishcovery_core.models.recipe import Base
from app.schemas.recipe import RecipeDetail, Ingredient, Nutrient, TemporalProcess

import re
from tqdm import tqdm


def insert_recipes(recipes):
    db: Session = SessionLocal()
    try:
        for r in tqdm(recipes, total=len(recipes), desc="Inserting recipes"):
            if "No Utensils Found" in (r.get("utensils_used") or  []):
                r["utensils_used"] = []

            if "recipe-default-images/image-01.svg" in (r.get("PrimaryImage") or ''):
                r["PrimaryImage"] = ""

            cuisine = r.get("Cuisine", "")
            cuisine = [c.strip() for c in cuisine.split(">>")]

            recipe = Recipe(
                recipe_id=r.get("Recipe ID"),
                title=r.get("Recipe Title"),
                description=None,
                cuisine_group=cuisine[0],
                cuisine_subregion=cuisine[1],
                cuisine_country=cuisine[2],
                    ingredients=[
                        Ingredient(
                            ingredient=i["Ingredient Name"],
                            quantity=i["Quantity"],
                            unit=i.get("Unit"),
                            state=i.get("State"),
                            energy_kcal=i.get("Energy (kcal)"),
                            carbohydrates=i.get("Carbohydrates"),
                            protein_g=i.get("Protein (g)"),
                            total_lipid_fat_g=i.get("Total Lipid (Fat) (g)"),
                        ).model_dump()
                        for i in (r.get("ingridients", []) + r.get("ingredients", []))
                        if i.get("Ingredient Name")
                    ],
                instructions=r.get("instructions"),
                utensils_used=r.get("utensils_used"),
                    temporal_process=[
                        TemporalProcess(
                            stage=tp.get("Stage"),
                            process_number=tp["Process Number"],
                            description=tp["Description"] or 'No Process Found',
                        ).model_dump()
                        for tp in r.get("temporal_process", [])
                    ],                
                cooking_time=r.get("Cooking Time"),
                preparation_time=r.get("Preparation Time"),
                    nutritional_profile=[
                        Nutrient(
                            nutrient=n.get("Nutrient"),
                            quantity=n.get("Quantity"),
                        ).model_dump()
                        for n in r.get("nutritional_profile", [])
                    ], 
                calories=r.get("Calories (KCal)"),
                protein=r.get("Protein (g)"),
                fat=r.get("Fat (g)"),
                carbohydrates=r.get("Carbohydrates (g)"),
                servings=r.get("Servings"),
                dietary_style=r.get("Dietary Style"),
                rating_overall = re.sub(r'recipe rated|stars|star', '' ,((r.get("rating") or {}).get('overall') or ''), flags=re.I).strip() or None,
                rating_count = re.sub(r'ratings|rating|\,', '' , ((r.get("rating") or {}).get('count') or  '').strip('()'), flags=re.I) or None,
                source=r.get("Source"),
                recipe_url=r.get("Recipe URL"),
                primary_image=r.get("PrimaryImage"),
                other_images=r.get("OtherImages"),
            )
            db.add(recipe)
        db.commit()
        print(f"Inserted {len(recipes)} recipes.")
    except Exception as e:
        db.rollback()
        print(f"Error inserting recipes: {e}")
        print(r)
        return
    finally:
        db.close()


Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)
data_dir = "data"  # path to your JSON files

for filename in os.listdir(data_dir):
    recipes = []
    print(filename)
    if filename.endswith(".json"):
        with open(os.path.join(data_dir, filename), "r", encoding="utf-8") as f:
            try:
                recipes = json.load(f)
                print(f"Loaded {len(recipes)} recipes from JSON.")
                insert_recipes(recipes)
            except json.JSONDecodeError as e:
                print(f"Error reading {filename}: {e}")
