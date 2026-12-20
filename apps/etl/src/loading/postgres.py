from tqdm import tqdm
import polars as pl
from sqlalchemy import Engine, UniqueConstraint, insert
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
    table: str | type,
    dataframe: pl.DataFrame,
    *,
    engine: Engine | None = None,
    batch_size: int = 1000,
    upsert: bool = True,
) -> int:
    """Load a Polars DataFrame in batches, upserting where a key is available.

    Existing rows without a supplied primary/unique key are left untouched and
    new rows are inserted. Related recipe rows must be loaded first.
    """
    model = table if isinstance(table, type) else TABLE_MODELS.get(table.lower())
    if model is None or not hasattr(model, "__table__"):
        raise ValueError(f"Unsupported database table: {table!r}")
    if batch_size < 1:
        raise ValueError("batch_size must be greater than zero")

    if not isinstance(dataframe, pl.DataFrame):
        raise TypeError("dataframe must be a Polars DataFrame")

    if dataframe.is_empty():
        return 0

    dataframe = _model_fields(model, dataframe)
    input_row_count = dataframe.height

    primary_keys = [column.name for column in model.__table__.primary_key.columns]
    unique_keys = [
        [column.name for column in constraint.columns]
        for constraint in model.__table__.constraints
        if isinstance(constraint, UniqueConstraint)
    ]

    with SessionLocal() as session, session.begin():
        for offset in tqdm(range(0, dataframe.height, batch_size)):
            batch_df = dataframe.slice(offset, batch_size)
            conflict_keys = next(
                (
                    keys
                    for keys in [primary_keys, *unique_keys]
                    if keys and all(key in batch_df.columns for key in keys)
                ),
                [],
            )
            if upsert and conflict_keys:
                duplicate_rows = batch_df.filter(
                    pl.struct(conflict_keys).is_duplicated()
                )
                import json
                with open("duplicate_rows.json", "w") as f:
                    json.dump(duplicate_rows.to_dicts(), f, indent=4)

                if not duplicate_rows.is_empty():
                    print(
                        f"Duplicate upsert keys in {model.__tablename__} "
                        f"for {conflict_keys}; rows will be reduced to the last occurrence:"
                    )
                    print(duplicate_rows)

            batch = batch_df.to_dicts()
            if not batch:
                continue

            if upsert and conflict_keys:
                statement = pg_insert(model.__table__).values(batch)
                update_values = {
                    column.name: statement.excluded[column.name]
                    for column in model.__table__.columns
                    if column.name in batch_df.columns
                    and column.name not in conflict_keys
                    and column.name not in primary_keys
                }
                if update_values:
                    statement = statement.on_conflict_do_update(
                        index_elements=conflict_keys,
                        set_=update_values,
                    )
                else:
                    statement = statement.on_conflict_do_nothing(
                        index_elements=conflict_keys
                    )
                session.execute(statement)
            else:
                session.execute(insert(model.__table__), batch)

    return input_row_count


def load_processed_to_postgres(
    dataframes: dict[str, pl.DataFrame],
    batch_size: int = 1000,
    upsert: bool = True,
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
        if name in normalized:
            results[name] = load_records(
                name,
                normalized[name],
                batch_size=batch_size,
                upsert=upsert,
            )
    return results
