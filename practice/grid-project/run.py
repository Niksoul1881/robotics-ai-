"""Local command line for a frozen-model, rolling one-hour forecast."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import pandas as pd
from sklearn.linear_model import LinearRegression
from hourly import audit
from solution import features, metrics, worst

ROOT = Path(__file__).resolve().parent
TRAIN_END = pd.Timestamp("2024-02-26", tz="UTC")
FINAL = pd.Timestamp("2024-03-11", tz="UTC")
COLS = ["lag_1", "lag_24", "lag_168"]
LOCK = ROOT / "plan.json"
RESULT = ROOT / "result.json"
HASHES = {
    "winter.csv": "a2769e993bb86548ab5f80252480cbf0a2b05e53ded0936313eecbc934fa3d57",
    "holdout.csv": "0c22d9ed70c09bbccf3d63288182f1037f82abedea6e546c96225bbbb4733f35",
}


def digest(name):
    return hashlib.sha256((ROOT / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def snapshot():
    return {f: digest(f) for f in ("decision.md", "run.py", "solution.py", "hourly.py",
                                    "requirements.txt", "test_project.py", "winter.csv")}


def load(final=False):
    names = ["winter.csv", "holdout.csv"] if final else ["winter.csv"]
    for name in names:
        if digest(name) != HASHES[name]:
            raise ValueError(f"Unexpected data version: {name}")
    raw = pd.concat([pd.read_csv(ROOT / name) for name in names], ignore_index=True)
    clock = pd.date_range("2024-01-01", periods=2016 if final else 1680, freq="h", tz="UTC")
    return audit(raw, clock)


def forecast(power, start, candidate):
    table = features(power.copy())
    if not table.index.equals(power.index) or list(table.columns) != ["actual"] + COLS:
        raise ValueError("Check index and feature columns")
    train = table.loc[table.index < TRAIN_END].dropna()
    result = table.loc[start:, ["actual", "lag_1"]].rename(columns={"lag_1": "baseline"})
    if candidate == "linear":
        model = LinearRegression().fit(train[COLS], train.actual)
        x = table.loc[start:, COLS].dropna()
        result["candidate"] = pd.Series(model.predict(x), index=x.index) if len(x) else float("nan")
    else:
        result["candidate"] = table.loc[start:, candidate]
    return result


def evaluate(data, start, candidate):
    frame = forecast(data.mw, start, candidate)
    n, base, chosen = metrics(frame)
    if n != len(frame.dropna()) or not n:
        raise ValueError("Check common coverage")
    return dict(hours=len(frame), compared=int(n), missing=int(data.mw.isna().sum()),
                repeated=int((data["size"] > 1).sum()), absent=int((data["size"] == 0).sum()),
                baseline_mae=float(base), candidate_mae=float(chosen),
                gain_pct=100 * (1 - float(chosen) / float(base)) if base else None,
                worst=[dict(hour=t.isoformat(), actual=float(frame.loc[t, "actual"]),
                            prediction=float(frame.loc[t, "candidate"]), error=float(e))
                       for t, e in worst(frame).items()])


def save_new(path, obj):
    body = json.dumps(obj, indent=2, allow_nan=False)
    with path.open("x", encoding="utf8") as file:
        file.write(body + "\n")
    print(body)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["validate", "freeze", "final", "show"])
    parser.add_argument("--candidate", choices=["linear", "lag_24", "lag_168"])
    args = parser.parse_args()
    if args.action == "show":
        print(RESULT.read_text(encoding="utf8"))
        return
    if args.action == "validate":
        data = load()
        for name in ["linear", "lag_24", "lag_168"]:
            result = evaluate(data, TRAIN_END, name)
            print(name, json.dumps(result, indent=2))
        return
    if args.action == "freeze":
        if not args.candidate:
            parser.error("Choose --candidate")
        if LOCK.exists() or RESULT.exists():
            parser.error("Decision already frozen")
        if "___" in (ROOT / "decision.md").read_text(encoding="utf-8-sig"):
            parser.error("Fill in decision.md first")
        subprocess.run([sys.executable, "-B", "-m", "unittest", "test_project"], cwd=ROOT, check=True)
        save_new(LOCK, dict(candidate=args.candidate, files=snapshot(),
                            validation=evaluate(load(), TRAIN_END, args.candidate)))
        return
    if RESULT.exists():
        parser.error("Already evaluated. Use show")
    plan = json.loads(LOCK.read_text(encoding="utf8"))
    if plan["files"] != snapshot():
        parser.error("Files changed since freeze")
    name = plan["candidate"]
    if name not in ("linear", "lag_24", "lag_168"):
        parser.error("Unknown candidate")
    result = evaluate(load(final=True), FINAL, name)
    save_new(RESULT, dict(candidate=name, plan_sha256=digest("plan.json"),
                          data_sha256=digest("holdout.csv"), **result))


if __name__ == "__main__":
    main()
