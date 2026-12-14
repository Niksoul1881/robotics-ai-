"""Week 3 lab: a deterministic, auditable sales forecast."""
import argparse
import json
from math import isfinite
from pathlib import Path
from statistics import mean

# Day, lag available at issuance, known promo plan, later actual.
TRAIN = [
    (7, 18, 0, 20), (8, 20, 1, 28), (9, 22, 0, 24),
    (10, 24, 1, 32), (11, 24, 0, 26), (12, 26, 1, 34),
]
TEST = [
    (13, 21, 0, 23), (14, 24, 1, 32), (15, 25, None, 31),
    (16, 40, 1, 41), (17, 25, 1, 18), (18, 22, 0, 25),
]


def fit(rows):
    normal = [y - x for _, x, p, y in rows if p == 0]
    promo = [y - x for _, x, p, y in rows if p == 1]
    return {
        "schema_version": 1,
        "model_id": "forecast-week-03",
        "trained_through": max(row[0] for row in rows),
        "base": mean(normal),
        "lift": mean(promo) - mean(normal),
        "fallback_shift": mean(normal + promo),
        "lag_min": min(row[1] for row in rows),
        "lag_max": max(row[1] for row in rows),
    }


def write_new_json(path, data):
    encoded = json.dumps(data, indent=2, allow_nan=False)
    with path.open("x", encoding="utf-8", newline="\n") as file:
        file.write(encoded + "\n")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_model(path):
    model = read_json(path)
    if not isinstance(model, dict):
        raise ValueError("Model must be a JSON object")
    if type(model.get("schema_version")) is not int or model["schema_version"] != 1:
        raise ValueError("Unsupported model schema")
    if not isinstance(model.get("model_id"), str) or not model["model_id"].strip():
        raise ValueError("Missing model identifier")
    for key in ("trained_through", "lag_min", "lag_max"):
        if type(model.get(key)) is not int or model[key] < 0:
            raise ValueError(f"{key} must be a non-negative integer")
    if model["lag_min"] > model["lag_max"]:
        raise ValueError("Invalid training range")
    for key in ("base", "lift", "fallback_shift"):
        value = model.get(key)
        if type(value) not in (int, float) or not isfinite(value):
            raise ValueError(f"{key} must be a finite number")
    return model


def forecast(model, lag, promo):
    if model["schema_version"] != 1:
        raise ValueError("Unsupported model schema")
    if type(lag) is not int or lag < 0:
        raise ValueError("Lag must be a non-negative integer")
    if promo is not None and (type(promo) is not int or promo not in (0, 1)):
        raise ValueError("Promo must be 0, 1 or None")
    if not model["lag_min"] <= lag <= model["lag_max"]:
        return lag, "outside_range"
    if promo is None:
        return lag + model["fallback_shift"], "missing_promo"
    return lag + model["base"] + model["lift"] * promo, "model"


def by_day(rows, required_fields):
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a non-empty list of daily records")
    indexed = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != required_fields:
            raise ValueError("Unexpected or missing daily record fields")
        day = row["day"]
        if type(day) is not int or day < 0:
            raise ValueError("Day must be a non-negative integer")
        if day in indexed:
            raise ValueError(f"Duplicate day: {day}")
        indexed[day] = row
    return indexed


def prepare(folder):
    folder.mkdir()
    write_new_json(folder / "inputs.json", [
        {"day": day, "lag": lag, "promo": promo}
        for day, lag, promo, _ in TEST
    ])
    write_new_json(folder / "facts.json", [
        {"day": day, "actual": actual}
        for day, _, _, actual in TEST
    ])


def issue(model, inputs):
    indexed = by_day(inputs, {"day", "lag", "promo"})
    if min(indexed) <= model["trained_through"]:
        raise ValueError("Test must follow training")
    rows = []
    for day, row in sorted(indexed.items()):
        value, mode = forecast(model, row["lag"], row["promo"])
        rows.append({
            "day": day, "lag": row["lag"], "promo": row["promo"],
            "forecast": value, "mode": mode,
        })
    return {"model_id": model["model_id"], "rows": rows}


def score(issued, facts):
    if not isinstance(issued, dict) or set(issued) != {"model_id", "rows"}:
        raise ValueError("Unexpected forecast document")
    predicted = by_day(issued["rows"], {"day", "lag", "promo", "forecast", "mode"})
    observed = by_day(facts, {"day", "actual"})
    if predicted.keys() != observed.keys():
        raise ValueError("Forecast and fact days do not match")
    for day, row in observed.items():
        if type(row["actual"]) is not int or row["actual"] < 0:
            raise ValueError(f"Actual must be a non-negative integer on day {day}")
        pred, lag = predicted[day]["forecast"], predicted[day]["lag"]
        if (type(lag) is not int or lag < 0 or type(pred) not in (int, float)
                or not isfinite(pred)):
            raise ValueError(f"Invalid issued quantities on day {day}")
    print(f"Model: {issued['model_id']}")
    paired_errors = []
    for day, row in sorted(predicted.items()):
        lag, pred, mode = row["lag"], row["forecast"], row["mode"]
        actual = observed[day]["actual"]
        paired_errors.append((abs(actual - lag), abs(actual - pred)))
        print(f"day={day}, actual={actual}, baseline={lag}, forecast={pred}, mode={mode}")
    print(f"Baseline MAE: {mean(a for a, _ in paired_errors):.2f}")
    print(f"Policy MAE: {mean(b for _, b in paired_errors):.2f}")


def evaluate(model, rows):
    inputs = [{"day": day, "lag": lag, "promo": promo} for day, lag, promo, _ in rows]
    facts = [{"day": day, "actual": actual} for day, _, _, actual in rows]
    score(issue(model, inputs), facts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_mutually_exclusive_group()
    commands.add_argument("--save", type=Path, help="write JSON model and evaluate the fixture")
    commands.add_argument("--load", type=Path, help="load JSON model and evaluate the fixture")
    commands.add_argument("--train", type=Path, help="save a model without evaluating it")
    commands.add_argument("--prepare", type=Path, help="make a new folder with inputs and facts")
    commands.add_argument("--issue", nargs=3, type=Path, metavar=("MODEL", "INPUTS", "OUTPUT"))
    commands.add_argument("--score", nargs=2, type=Path, metavar=("ISSUED", "FACTS"))
    args = parser.parse_args()
    try:
        if args.prepare:
            prepare(args.prepare)
        elif args.train:
            write_new_json(args.train, fit(TRAIN))
        elif args.issue:
            model_path, inputs_path, output_path = args.issue
            write_new_json(output_path, issue(load_model(model_path), read_json(inputs_path)))
        elif args.score:
            forecast_path, facts_path = args.score
            issued, facts = read_json(forecast_path), read_json(facts_path)
            score(issued, facts)
        else:
            model = load_model(args.load) if args.load else fit(TRAIN)
            if args.save:
                write_new_json(args.save, model)
            evaluate(model, TEST)
    except (ValueError, OSError, OverflowError) as exc:
        parser.exit(2, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
