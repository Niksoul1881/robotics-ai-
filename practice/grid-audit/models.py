"""Три предложения на проверку. Не редактируй до первого отчёта."""
from compare import CUT, compare


def north(power):
    signal = power.rolling(3).mean()
    return signal.loc[CUT:]


def east(power):
    return compare(power)[1]["linear"]


def west(power):
    previous = power.shift(1)
    correction = (power - previous).mean()
    return (previous + correction).loc[CUT:]


MODELS = {"north": north, "east": east, "west": west}
