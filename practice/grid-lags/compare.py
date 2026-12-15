"""One-hour forecasts updated each hour. Fit once before the validation window."""
from pathlib import Path
import pandas as pd
from sklearn.linear_model import LinearRegression
from hourly import audit

HERE = Path(__file__).resolve().parent
CLOCK = pd.date_range("2024-01-01", periods=70 * 24, freq="h", tz="UTC")
CUT = pd.Timestamp("2024-02-26", tz="UTC")
LAGS = [1, 24, 168]
FEATURES = [f"lag_{k}" for k in LAGS]


def read():
    raw = pd.read_csv(HERE / "winter.csv", keep_default_na=False, na_values=[""])
    return audit(raw, CLOCK)["mw"]


def compare(power):
    if not power.index.equals(CLOCK):
        raise ValueError("Check UTC calendar")
    pairs = power.to_frame("actual")
    for k in LAGS:
        pairs[f"lag_{k}"] = power.shift(k)
    train = pairs.loc[pairs.index < CUT].dropna()
    valid = pairs.loc[pairs.index >= CUT].copy()
    model = LinearRegression().fit(train[FEATURES], train["actual"])
    ready = valid[FEATURES].notna().all(axis=1)
    valid["linear"] = float("nan")
    if ready.any():
        valid.loc[ready, "linear"] = model.predict(valid.loc[ready, FEATURES])
    return train, valid, model


def score(valid):
    common = valid.dropna()
    if common.empty:
        raise ValueError("No common hours")
    errors = common[FEATURES + ["linear"]].sub(common.actual, axis=0).abs()
    return errors.mean()


if __name__ == "__main__":
    train, valid, model = compare(read())
    print(f"train={len(train)} common={len(valid.dropna())}/{len(valid)}")
    print(valid.iloc[0].to_string())
    print("weights", model.coef_, "intercept", model.intercept_)
    print(score(valid).round(3).to_string())
