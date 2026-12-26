from typing import List
import re
import polars as pl


def parse_instruction(instruction: str):
    if not instruction:
        return {
            "step_no": None,
            "text": None
        }

    regex = re.search(r'^(\d{1,})\.(.*)', instruction)
    if not regex:
        return {
            "step_no": None,
            "text": instruction.strip()
        }

    step_np = int(regex.group(1))
    text = regex.group(2).strip()
    if text:
        text = text[0].upper() + text[1:]

    return {
        "step_no": step_np,
        "text": text
    } 


def transform_instructions(df: pl.DataFrame) -> pl.DataFrame:
    """
    Transform the instructions list into a structured format.
    """
    df = df.explode("data")
    # drop duplicates
    df = df.unique(subset=["recipe_id", "data"], keep="first")
    df = df.with_columns(
        pl.col("data").map_elements(parse_instruction, return_dtype=pl.Struct([
            pl.Field("step_no", pl.Int64),
            pl.Field("text", pl.Utf8)
        ])).alias("instructions")
    )

    df = df.unnest("instructions")
    df = df.drop("data")
    return df
