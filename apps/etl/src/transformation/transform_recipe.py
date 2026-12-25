from transformation.utils import get_country_from_cuisine

import re
import polars as pl
from fractions import Fraction


RECIPE_KEY_MAPPING = {
    "Recipe ID": "recipe_id",
    "Recipe Title": "recipe_name",
    "Country": "country",
    "Cuisine": "cuisine_raw",
    "Servings": "servings_raw",
    "Calories (KCal)": "calories_total",
    "Protein (g)": "protein_g_total",
    "Fat (g)": "fat_g_total",
    "Carbohydrates (g)": "carbs_g_total",
    "Cooking Time": "cooking_time",
    "Preparation Time": "preparation_time",
    "Dietary Style": "dietary_style",
    "Source": "source",
    "Recipe URL": "recipedb_url",
    "PrimaryImage": "primary_image",
    "OtherImages": "other_images",
    "filename": "filename",
}


def parse_qty(raw):
    """'1' -> 1.0, '1/2' -> 0.5, '1 1/2' -> 1.5, None/'' -> None; ranges like '2-3' -> None (flag it)."""
    if raw in (None, ""):
        return None
    try:
        return float(sum(Fraction(p) for p in str(raw).split()))
    except (ValueError, ZeroDivisionError):
        return None


def parse_cuisine(cuisine_str):
    """
    "African >> Middle Eastern >> Egyptian"
    """
    if not cuisine_str:
        return []

    splitted = cuisine_str.split(">>")
    continent = splitted[0].strip()
    region = splitted[1].strip() if len(splitted) > 1 else ""
    cuisine = splitted[2].strip() if len(splitted) > 2 else ""
    country = get_country_from_cuisine(cuisine)

    return {
        "continent": continent,
        "region": region,
        "cuisine": cuisine,
        "country": country
    }


def parse_servings(servings_str):
    """
    parse servings and return in min and max separately.
    Example: "5", "5-7"
    """
    if not servings_str or not re.search(r'\d', servings_str):
        return {
            "serving_quantity_min": None,
            "serving_quantity_max": None,
            "serving_unit": None
        }

    if '-' not in servings_str and servings_str.isdigit():
        return {
            "serving_quantity_min": parse_qty(servings_str),
            "serving_quantity_max": parse_qty(servings_str),
            "serving_unit": "servings"
        }

    if re.search(r'^\d{1,}\s*-\s*\d{1,}$', servings_str):
        return {
            "serving_quantity_min": parse_qty(servings_str.split('-')[0].strip()),
            "serving_quantity_max": parse_qty(servings_str.split('-')[1].strip()),
            "serving_unit": "servings"
        }

    # Serving-related units
    serving_pattern = (
        r'([0-9\-]{1,})\s*(servings?|portions?|persons?|people|serves)\s*$'
    )
        
    if match := re.match(serving_pattern, servings_str, re.I):
        serving_str = match.group(1).strip()
        serving_min = serving_str.split('-')[0].strip()
        serving_max = serving_str.split('-')[1].strip() if '-' in serving_str else serving_min
 
        return {
            "serving_quantity_min": parse_qty(serving_min),
            "serving_quantity_max": parse_qty(serving_max),
            "serving_unit": "servings"
        }

    # cleanup
    servings_str = re.sub(r'\(.*|approximately|approx\.|approx', '', servings_str, flags=re.I).strip()
    servings_str = servings_str.strip(',. ')

    # for general matches
    regex = re.compile(r'([0-9\-]{1,}(\s\d\/\d)?)\s*(.*)$')
    if match := regex.match(servings_str):
        quantity_str = match.group(1).strip()
        unit_str = match.group(3).strip()

        if '-' in quantity_str:
            serving_quantity_min, serving_quantity_max = [q.strip() for q in quantity_str.split('-')]
        else:
            serving_quantity_min = serving_quantity_max = quantity_str

        return {
            "serving_quantity_min": parse_qty(serving_quantity_min),
            "serving_quantity_max": parse_qty(serving_quantity_max),
            "serving_unit": unit_str
        }

    # if no match, log and return None
    print(f"Could not parse servings: {servings_str}")
    return {
        "serving_quantity_min": None,
        "serving_quantity_max": None,
        "serving_unit": None
    }


def parse_cooking_time(cooking_time_str):
    """
    Parses a cooking time string and returns the total time in minutes.
    Supports formats like "1 hour 30 minutes", "45 minutes", "2 hours", etc.
    """
    if not cooking_time_str and cooking_time_str != "0":
        return None

    if cooking_time_str == "0":
        return 0

    total_minutes = 0
    regexes = [
        r'(\d{1,}) hour[s]? (\d{1,}) minute[s]?',
        r'(\d{1,}) hour[s]?',
        r'(\d{1,}) minute[s]?'
    ]

    for regex in regexes:
        if match := re.match(regex, cooking_time_str):
            if 'hour' in regex:
                total_minutes += int(match.group(1)) * 60
                if len(match.groups()) > 1:
                    total_minutes += int(match.group(2))
            else:
                total_minutes += int(match.group(1))

            break

    return int(total_minutes)


def parse_preperation_time(preperation_time_str):
    return parse_cooking_time(preperation_time_str)


def parse_image(image_str):
    if not image_str:
        return None
    
    # if placeholder image, return None
    if re.search(r'placeholder|no-image|default-image', image_str, flags=re.I):
        return None

    return image_str


def transform_recipe(df: pl.DataFrame) -> pl.DataFrame:
    """
    Parse the recipe object and return a structured dictionary.
    """
    df = df.with_columns(
        pl.col("data").struct.unnest()
    )

    # appears once with the extraction dict and once with extracted data, so drop the duplicate
    df = df.drop(['recipe_id'])

    # rename columns
    df = df.rename(RECIPE_KEY_MAPPING)

    # use country from cuisine_raw
    df = df.drop(["country"])

    df = df.with_columns(
        pl.col("cuisine_raw").map_elements(parse_cuisine, return_dtype=CUISINE_SCHEMA).alias("cuisine_info"),
        pl.col("servings_raw").map_elements(parse_servings, return_dtype=SERVINGS_SCHEMA).alias("servings_info"),
        pl.col("cooking_time").map_elements(parse_cooking_time, return_dtype=pl.Int64).alias("cooking_time_minutes"),
        pl.col("preparation_time").map_elements(parse_preperation_time, return_dtype=pl.Int64).alias("preparation_time_minutes"),
        pl.col("primary_image").map_elements(parse_image, return_dtype=pl.Utf8),
        pl.col("other_images").map_elements(lambda imgs: [parse_image(img) for img in imgs if parse_image(img)], return_dtype=OTHER_IMAGES_SCHEMA)
    )

    # convert dietary_style to list of strings
    df = df.with_columns(
        pl.col("dietary_style").str.split(",").list.eval(pl.element().str.strip_chars())
    )

    # dict to cols
    df = df.unnest(["cuisine_info", "servings_info"])
    df = df.drop(["cuisine_raw", "servings_raw", "data"])

    # # countries df
    # countries_df = df.select("country").unique().drop_nulls().with_row_index("country_id", offset=1)
    # # get country_id for each recipe and drop it's name
    # df = df.join(countries_df, on="country", how="left").drop("country")

    return df


OTHER_IMAGES_SCHEMA = pl.List(pl.Utf8)
SERVINGS_SCHEMA = pl.Struct([
    pl.Field("serving_quantity_min", pl.Float64),
    pl.Field("serving_quantity_max", pl.Float64),
    pl.Field("serving_unit", pl.Utf8)
])
CUISINE_SCHEMA = pl.Struct([
    pl.Field("continent", pl.Utf8),
    pl.Field("region", pl.Utf8),
    pl.Field("cuisine", pl.Utf8),
    pl.Field("country", pl.Utf8)
])