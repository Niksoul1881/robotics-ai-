"""Заполни три функции, сохрани имена и порядок столбцов."""
import pandas as pd


def features(power):
    """Таблица actual, lag_1, lag_24, lag_168 с исходным индексом, включая пропуски."""
    raise NotImplementedError("Собери лаги из полной часовой сетки")


def metrics(frame):
    """По общим часам верни (число сравнений, MAE baseline, MAE candidate)."""
    raise NotImplementedError("Оставь только общие часы")


def worst(frame):
    """Серия трёх ошибок actual − candidate по убыванию модуля, затем по времени."""
    raise NotImplementedError("Сохрани знак и временные метки")
