import re
import polars as pl


def parse_rating(rating):
    overall = rating.get("overall")
    count = rating.get("count")
    if not overall or not count:
        return {
            "total_ratings": None,
            "average_rating": None,
            "rating_str": None
        }

    total_ratings = re.search(r'\d{1,}', count).group(0)
    average_rating = re.search(r'\s[0-9\.]{1,}\s', overall).group(0).strip()
    return {
        "total_ratings": total_ratings,
        "average_rating": average_rating,
        "rating_str": rating.get("str")
    }


def transform_rating(df: pl.DataFrame) -> pl.DataFrame:
    df = df.with_columns(
        pl.col("data").map_elements(parse_rating, return_dtype=pl.Struct([
            pl.Field("total_ratings", pl.Int64),
            pl.Field("average_rating", pl.Float64),
            pl.Field("rating_str", pl.Utf8)
        ])).alias("ratings")
    )
    df = df.unnest("ratings")
    df = df.drop("data")
    return df