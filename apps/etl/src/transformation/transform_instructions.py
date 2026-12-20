from typing import List
import re
import polars as pl


def parse_instruction(instruction: str):
    if not instruction:
        return {
            "step_no": None,
            "text": None
        }

    regex = re.compile(r'^(\d{1,})\.')
    text = regex.sub('', instruction).strip()
    return {
            "step_no": int(regex.search(instruction).group(1)),
            "text": text[0].upper() + text[1:]
        }   


def transform_instructions(df: pl.DataFrame) -> pl.DataFrame:
    """
    Transform the instructions list into a structured format.
    """
    df = df.explode("data")
    df = df.with_columns(
        pl.col("data").map_elements(parse_instruction, return_dtype=pl.Struct([
            pl.Field("step_no", pl.Int64),
            pl.Field("text", pl.Utf8)
        ])).alias("instructions")
    )
    df = df.unnest("instructions")
    df = df.drop("data")
    return df
