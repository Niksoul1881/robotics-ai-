"""Учебный ряд мощности в МВт. Индекс совпадает с часом UTC."""
import numpy as np
from sklearn.linear_model import LinearRegression

POWER = [80, 84, 88, 92, 96, 92, 88, 84, 86, 94, 100, 98]


def forecast(values, first=6):
    y = np.asarray(values, dtype=float)
    if y.ndim != 1 or not 3 <= first < len(y):
        raise ValueError("Нужны одномерный ряд, минимум две пары и час для проверки")
    if not np.isfinite(y).all():
        raise ValueError("Пропуск или бесконечность в ряду")
    x_train = y[:first - 1, None]
    y_train = y[1:first]
    model = LinearRegression().fit(x_train, y_train)
    baseline = y[first - 1:-1]
    predictions = model.predict(baseline[:, None])
    return model, y[first:], baseline, predictions


def mae(actual, predicted):
    if actual.shape != predicted.shape or not actual.size:
        raise ValueError("Проверь формы массивов и число пар")
    return np.abs(actual - predicted).mean()


if __name__ == "__main__":
    model, actual, base, pred = forecast(POWER)
    print(f"Коэффициент {model.coef_[0]:.2f}, сдвиг {model.intercept_:.2f}")
    print("Час  Факт  Правило  Модель")
    for hour, (y, b, p) in enumerate(zip(actual, base, pred), start=6):
        print(f"{hour:02d}   {y:5.1f}  {b:7.1f}  {p:6.1f}")
    print(f"MAE правила {mae(actual, base):.3f} МВт")
    print(f"MAE модели  {mae(actual, pred):.3f} МВт")
