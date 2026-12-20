import polars as pl


renamed_map = {
    "Energy (kcal)": "energy_kcal",
    "Energy (kJ)": "energy_kj",
    "Protein (g)": "protein_g",
    "Adjusted Protein (g)": "adjusted_protein_g",
    "Total lipid (fat) (g)": "total_fat_g",
    "Carbohydrate, by difference (g)": "carbohydrates_g",
    "Fiber, total dietary (g)": "fiber_g",
    "Sugars, total (g)": "sugars_g",
    "Starch (g)": "starch_g",
    "Water (g)": "water_g",
    "Ash (g)": "ash_g",
    "Cholesterol (mg)": "cholesterol_mg",
    "Sodium, Na (mg)": "sodium_mg",
    "Potassium, K (mg)": "potassium_mg",
    "Calcium, Ca (mg)": "calcium_mg",
    "Iron, Fe (mg)": "iron_mg",
    "Magnesium, Mg (mg)": "magnesium_mg",
    "Phosphorus, P (mg)": "phosphorus_mg",
    "Zinc, Zn (mg)": "zinc_mg",
    "Copper, Cu (mg)": "copper_mg",
    "Manganese, Mn (mg)": "manganese_mg",
    "Selenium, Se (g)": "selenium_g",
    "Vitamin A, RAE (g)": "vitamin_a_rae_g",
    "Vitamin A, IU (IU)": "vitamin_a_iu",
    "Retinol (g)": "retinol_g",
    "Vitamin C, total ascorbic acid (mg)": "vitamin_c_mg",
    "Vitamin D (IU)": "vitamin_d_iu",
    "Vitamin D (D2 + D3) (g)": "vitamin_d_g",
    "Vitamin D2 (ergocalciferol) (g)": "vitamin_d2_g",
    "Vitamin D3 (cholecalciferol) (g)": "vitamin_d3_g",
    "Vitamin E (alpha-tocopherol) (mg)": "vitamin_e_mg",
    "Vitamin E, added (mg)": "vitamin_e_added_mg",
    "Vitamin K (phylloquinone) (g)": "vitamin_k_g",
    "Thiamin (mg)": "thiamin_mg",
    "Riboflavin (mg)": "riboflavin_mg",
    "Niacin (mg)": "niacin_mg",
    "Pantothenic acid (mg)": "pantothenic_acid_mg",
    "Vitamin B-6 (mg)": "vitamin_b6_mg",
    "Vitamin B-12 (g)": "vitamin_b12_g",
    "Vitamin B-12, added (g)": "vitamin_b12_added_g",
    "Folate, total (g)": "folate_total_g",
    "Folate, DFE (g)": "folate_dfe_g",
    "Folate, food (g)": "folate_food_g",
    "Folic acid (g)": "folic_acid_g",
    "Choline, total (mg)": "choline_mg",
    "Caffeine (mg)": "caffeine_mg",
    "Alcohol, ethyl (g)": "alcohol_g",
    "Total lipid (fat) (g)": "total_fat_g",
    "Fatty acids, total saturated (g)": "saturated_fat_g",
    "Fatty acids, total monounsaturated (g)": "monounsaturated_fat_g",
    "Fatty acids, total polyunsaturated (g)": "polyunsaturated_fat_g",
    "Fatty acids, total trans (g)": "trans_fat_g",
    "Phytosterols (mg)": "phytosterols_mg",
    "Beta-sitosterol (mg)": "beta_sitosterol_mg",
    "Campesterol (mg)": "campesterol_mg",
    "Stigmasterol (mg)": "stigmasterol_mg",
    "Carotene, beta (g)": "beta_carotene_g",
    "Carotene, alpha (g)": "alpha_carotene_g",
    "Lutein + zeaxanthin (g)": "lutein_zeaxanthin_g",
    "Lycopene (g)": "lycopene_g",
    "Cryptoxanthin, beta (g)": "beta_cryptoxanthin_g",
    "Betaine (mg)": "betaine_mg",
    "Theobromine (mg)": "theobromine_mg",
}


def transform_nutrition(df: pl.DataFrame) -> pl.DataFrame:
    df = (
        df
        .explode('data')
        .unnest()
    )
    # df = df.with_columns(
    #     pl.col("Nutrient").replace(renamed_map)
    # )

    df = df.rename({"Nutrient": "nutrient", "Quantity": "quantity"})
    

    return df
