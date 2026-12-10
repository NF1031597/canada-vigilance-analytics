
"""Export utilities for Canada Vigilance analysis results."""

import pandas as pd


def dataframe_to_csv_bytes(dataframe: pd.DataFrame) -> bytes:
    """Convert a DataFrame into UTF-8 CSV bytes without its index."""

    return dataframe.to_csv(
        index=False,
        encoding="utf-8-sig",
    ).encode("utf-8-sig")
