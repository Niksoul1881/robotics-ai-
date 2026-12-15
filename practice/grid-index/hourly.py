"""Audit one UTC series and evaluate hourly persistence on valid neighbouring pairs."""
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CALENDAR = pd.date_range("2024-01-01", periods=56 * 24, freq="h", tz="UTC")


def audit(raw, calendar=CALENDAR):
    frame = raw.copy()
    frame["ts"] = pd.to_datetime(frame["ts"], format="%Y-%m-%dT%H:%MZ", utc=True)
    if not frame["ts"].isin(calendar).all():
        raise ValueError("Time outside the grid")
    frame["mw"] = pd.to_numeric(frame["mw"], errors="raise")
    known = frame["mw"].dropna()
    if not np.isfinite(known).all() or (known < 0).any():
        raise ValueError("Invalid demand")
    stats = frame.groupby("ts")["mw"].agg(["size", "count", "first"])
    stats = stats.reindex(calendar)
    cols = ["size", "count"]
    stats[cols] = stats[cols].fillna(0).astype(int)
    ok = stats["size"].eq(1) & stats["count"].eq(1)
    stats["mw"] = stats.pop("first").where(ok)
    stats["forecast"] = stats["mw"].shift(1)
    stats["error"] = stats["mw"] - stats["forecast"]
    return stats


def summary(table):
    errors = table["error"].dropna().to_numpy(dtype=float)
    if not errors.size:
        raise ValueError("No complete pairs")
    return errors.size, np.abs(errors).mean()


if __name__ == "__main__":
    path = HERE / "readings.csv"
    if not path.exists():
        path = HERE.parent / "grid-sql" / "readings.csv"
    data = pd.read_csv(path, keep_default_na=False, na_values=[""])
    table = audit(data)
    n, mae = summary(table)
    print(table.loc[table["mw"].isna(), ["size", "count"]].to_string())
    print(f"pairs={n}/{len(table)-1} MAE={mae:.3f} MW")
    print(f"worst={table['error'].abs().idxmax()} absolute={table['error'].abs().max():.1f} MW")
