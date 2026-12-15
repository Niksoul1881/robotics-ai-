"""Заполни две функции. Оси и заголовки уже созданы."""
def draw_load(ax, day):
    """Две линии с подписями, разные маркеры и стили. Время в часах UTC."""
    x = day.index.hour
    raise NotImplementedError("Нарисуй факт и прогноз")


def draw_errors(ax, day):
    """Столбцы ошибок только в доступные часы и горизонтальная линия нуля."""
    valid = day["error"].dropna()
    raise NotImplementedError("Покажи ошибки со знаком")
