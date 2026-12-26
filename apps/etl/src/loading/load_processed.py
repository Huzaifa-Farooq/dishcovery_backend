import polars as pl
import os
from loguru import logger

from loading.postgres import load_processed_to_postgres


def load_processed(
    dataframes_dict,
    output_dir,
    load_to_database=True,
):
    os.makedirs(output_dir, exist_ok=True)
    for name, df in dataframes_dict.items():
        output_path = os.path.join(
            output_dir,
            f"{name}.parquet"
        )

        df.write_parquet(output_path)

    logger.info(f"Processed datasets saved to {output_dir}.")

    if not load_to_database:
        return {}

    row_counts = load_processed_to_postgres(dataframes_dict)

    for table, count in row_counts.items():
        logger.info(f"Loaded {count} {table} records into PostgreSQL.")
    return row_counts
