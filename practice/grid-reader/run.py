"""Проверка прогноза на данных станции. Отдельно можно запустить только чтение."""
import argparse
from pathlib import Path
from reader import load_series

parser = argparse.ArgumentParser()
parser.add_argument("--station", default="RIVER")
parser.add_argument("--file", type=Path, default=Path(__file__).with_name("meters.csv"))
parser.add_argument("--read-only", action="store_true")
args = parser.parse_args()
power = load_series(args.file, args.station, "2024-01-01T00:00Z", 12)
print(args.station, power)
if not args.read_only:
    from forecast import forecast, mae
    model, actual, base, pred = forecast(power)
    print(f"a={model.coef_[0]:.3f} b={model.intercept_:.3f}")
    for hour, (y, b, p) in enumerate(zip(actual, base, pred, strict=True), 6):
        print(f"{hour:02d}:00 UTC  факт {y:.1f}  правило {b:.1f}  модель {p:.1f}")
    print(f"MAE правила {mae(actual, base):.3f} МВт")
    print(f"MAE модели  {mae(actual, pred):.3f} МВт")
