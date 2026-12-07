"""Week 3 lab: a deterministic, auditable sales forecast."""
import argparse
import json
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

def evaluate(model, rows):
    if min(row[0] for row in rows) <= model["trained_through"]:
        raise ValueError("Test must follow training")
    paired_errors = []
    for day, lag, promo, actual in rows:
        pred, mode = forecast(model, lag, promo)
        paired_errors.append((abs(actual - lag), abs(actual - pred)))
        print(f"day={day}, actual={actual}, baseline={lag}, forecast={pred}, mode={mode}")
    print(f"Baseline MAE: {mean(a for a, _ in paired_errors):.2f}")
    print(f"Policy MAE: {mean(b for _, b in paired_errors):.2f}")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", type=Path, help="write JSON model to a new file")
    parser.add_argument("--load", type=Path, help="load JSON model instead of training")
    args = parser.parse_args()
    if args.save and args.load:
        parser.error("Choose either --save or --load")
    if args.load:
        model = json.loads(args.load.read_text(encoding="utf-8"))
    else:
        model = fit(TRAIN)
    if args.save:
        with args.save.open("x", encoding="utf-8") as file:
            json.dump(model, file, indent=2)
    print(f"Model: {model['model_id']}")
    evaluate(model, TEST)

if __name__ == "__main__":
    main()
