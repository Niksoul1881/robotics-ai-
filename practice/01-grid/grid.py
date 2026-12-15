"""Практикум 01. Учебные значения мощности в МВт."""
VALUES = [80, 84, None, 92, 88, 96]


def forecast(values):
    """Верни список прогнозов по последнему доступному показанию."""
    raise NotImplementedError("Допиши forecast")


def mae(actual, predicted):
    """Верни среднюю абсолютную ошибку только для полных пар."""
    raise NotImplementedError("Допиши mae")


if __name__ == "__main__":
    predictions = forecast(VALUES)
    print("Прогнозы:", predictions)
    print("MAE, МВт:", mae(VALUES, predictions))
