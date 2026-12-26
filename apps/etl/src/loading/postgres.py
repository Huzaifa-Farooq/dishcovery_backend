from tqdm import tqdm
import polars as pl
from loguru import logger
from sqlalchemy.dialects.postgresql import insert as pg_insert

from dishcovery_core.models import (
    Ingredient,
    Instruction,
    Nutrition,
    Rating,
    Recipe,
    TemporalProcess,
    Utensil,
)
from database.connection import SessionLocal


TABLE_MODELS = {
    "recipe": Recipe,
    "recipes": Recipe,
    "ingredients": Ingredient,
    "instructions": Instruction,
    "nutrition": Nutrition,
    "ratings": Rating,
    "rating": Rating,
    "temporal_process": TemporalProcess,
    "utensils": Utensil,
}


def _model_fields(model: type, df: pl.DataFrame) -> pl.DataFrame:
    """Filter records to only include fields present in the model's table."""
    columns = {column.key for column in model.__table__.columns}
    df = df.select([col for col in df.columns if col in columns])
    return df


def load_records(
    key: str,
    df: pl.DataFrame,
    batch_size: int = 5_000,
) -> int:
    """
    Upsert df into its table. Returns the number of rows inserted or changed
    """
    model = TABLE_MODELS.get(key)
    if model is None or not hasattr(model, "__table__"):
        raise ValueError(f"Unsupported database table: {key}")

    if df.is_empty():
        return 0

    df = _model_fields(model, df)
    table = model.__table__
    keys = model.upsert_keys

    extra = set(df.columns) - {c.key for c in table.columns}
    missing = set(keys) - set(df.columns)
    if extra:
        raise ValueError(f"{key}: columns not in table: {sorted(extra)}")
    if missing:
        raise ValueError(f"{key}: missing key columns: {sorted(missing)}")

    update_cols = [c for c in df.columns if c not in keys]
    changed = 0

    for offset in range(0, df.height, batch_size):
        rows = df.slice(offset, batch_size).to_dicts()
        if not rows:
            continue

        statement = pg_insert(table).values(rows)
        if update_cols:
            update_values = {
                column: statement.excluded[column]
                for column in update_cols
            }
            statement = statement.on_conflict_do_update(
                index_elements=keys,
                set_=update_values,
            )
        else:
            statement = statement.on_conflict_do_nothing(
                index_elements=keys,
            )

        with SessionLocal() as session:
            res = session.execute(statement)
            changed += res.rowcount
            session.commit()

    return changed


def load_processed_to_postgres(
    dataframes: dict[str, pl.DataFrame],
    batch_size: int = 1000,
) -> dict[str, int]:
    normalized = {
        ("recipe" if name == "recipes" else "ratings" if name == "rating" else name): value
        for name, value in dataframes.items()
    }
    order = (
        "recipe",
        "ingredients",
        "instructions",
        "nutrition",
        "ratings",
        "temporal_process",
        "utensils",
    )
    unsupported = set(normalized) - set(order)
    if unsupported:
        raise ValueError(f"Unsupported processed dataset(s): {', '.join(sorted(unsupported))}")

    results: dict[str, int] = {}
    for name in order:
        logger.info("Loading {} records into PostgreSQL...", name)
        results[name] = load_records(
            name,
            normalized[name],
            batch_size=batch_size,
        )
    return results
