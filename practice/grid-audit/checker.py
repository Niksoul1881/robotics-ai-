import numpy as np
from compare import CUT, CLOCK, read
from models import MODELS


def first_change(predict, power, at):
    """Верни первую изменившуюся метку до at включительно или None."""
    if at not in CLOCK or at < CUT:
        raise ValueError("Choose a validation hour")
    # Сделай независимые копии. В одной прибавь 5000 ко всем значениям от at.
    # Сравни прогнозы до at включительно. Оба индекса должны совпадать с CLOCK от CUT.
    # Используй np.isclose с rtol=0, atol=1e-8, equal_nan=True.
    raise NotImplementedError("Сравни две версии прошлого")


if __name__ == "__main__":
    power = read()
    for name, predict in MODELS.items():
        forecast = predict(power)
        error = (power.loc[CUT:] - forecast).abs()
        print(name, "MAE", round(error.mean(), 3), "n", error.count())
        for at in CLOCK[CLOCK >= CUT][[0, 27, 168, 335]]:
            print(" ", at, "->", first_change(predict, power, at))
