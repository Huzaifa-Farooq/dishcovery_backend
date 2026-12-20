import polars as pl


RECIPE_STAGING_SCHEMA = pl.Struct([
    pl.Field("recipe_id", pl.Int64),
    pl.Field("data", pl.Struct([
        pl.Field("Recipe ID", pl.Int64),
        pl.Field("Recipe Title", pl.Utf8),
        pl.Field("Country", pl.Utf8),
        pl.Field("Cuisine", pl.Utf8),
        pl.Field("Servings", pl.Utf8),
        pl.Field("Calories (KCal)", pl.Float64),
        pl.Field("Protein (g)", pl.Float64),
        pl.Field("Fat (g)", pl.Float64),
        pl.Field("Carbohydrates (g)", pl.Float64),
        pl.Field("Cooking Time", pl.Utf8),
        pl.Field("Preparation Time", pl.Utf8),
        pl.Field("Dietary Style", pl.Utf8),
        pl.Field("Source", pl.Utf8),
        pl.Field("Recipe URL", pl.Utf8),
        pl.Field("PrimaryImage", pl.Utf8),
        pl.Field("OtherImages", pl.List(pl.Utf8)),
        pl.Field("filename", pl.Utf8),
    ]))
    ])

INGREDIENTS_STAGING_SCHEMA = pl.Struct([
    pl.Field("recipe_id", pl.Int64),
    pl.Field("data", pl.List(pl.Struct([
        pl.Field("Ingredient Name", pl.Utf8),
        pl.Field("Quantity", pl.Float64),
        pl.Field("Unit", pl.Utf8),
        pl.Field("State", pl.Utf8),
        pl.Field("Energy (kcal)", pl.Float64),
        pl.Field("Carbohydrates", pl.Float64),
        pl.Field("Protein (g)", pl.Float64),
        pl.Field("Total Lipid (Fat) (g)", pl.Float64),
    ])))
    ])


INSTRUCTIONS_STAGING_SCHEMA = pl.Struct([
    pl.Field("recipe_id", pl.Int64),
    pl.Field("data", pl.List(pl.Utf8)),
    ])


NUTRITION_STAGING_SCHEMA = pl.Struct([
    pl.Field("recipe_id", pl.Int64),
    pl.Field("data", pl.List(pl.Struct([
        pl.Field("Nutrient", pl.Utf8),
        pl.Field("Quantity", pl.Float64),
    ])))
])


RATING_STAGING_SCHEMA = pl.Struct([
    pl.Field("recipe_id", pl.Int64),
    pl.Field("data", pl.Struct([
        pl.Field("count", pl.Float64),
        pl.Field("overall", pl.Int64),
        pl.Field("str", pl.Utf8),
    ]))
])

TEMPORAL_STAGING_SCHEMA = pl.Struct([
    pl.Field("recipe_id", pl.Int64),
    pl.Field("data", pl.List(pl.Struct([
        pl.Field("Process Number", pl.Int64),
        pl.Field("Stage", pl.Utf8),
        pl.Field("Description", pl.Utf8),
    ])))
])

UTENSILS_STAGING_SCHEMA = pl.Struct([
    pl.Field("recipe_id", pl.Int64),
    pl.Field("data", pl.List(pl.Utf8)),
])

