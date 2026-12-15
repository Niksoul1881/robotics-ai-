"""Заполни три функции. Запускай тесты из папки с этим файлом."""
import csv
from datetime import datetime, timedelta, timezone
from math import isfinite
from pathlib import Path


def parse_mw(raw):
    """Преобразуй строку в конечное число от нуля. Ошибка — ValueError."""
    raise NotImplementedError("Шаг 1. Проверь мощность")


def parse_hour(raw):
    """Прими ISO 8601 со смещением, верни начало часа в UTC. Ошибка — ValueError."""
    raise NotImplementedError("Шаг 2. Проверь время")


def load_series(path, station, start, count):
    """Верни count значений от start включительно. Условия в README.md."""
    if count <= 0:
        raise ValueError("count должен быть положительным")
    first = parse_hour(start)
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        # Сначала отфильтруй станцию, затем разбери время выбранных строк.
        # Собери словарь нужного интервала и проверь каждый ожидаемый час.
        raise NotImplementedError("Шаг 3. Собери полный ряд")
