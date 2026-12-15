# Неделя 2. Два графика за один день

Python 3.13, VS Code. В терминале распакованной папки выполни команды по одной.

    py -3.13 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
    .\.venv\Scripts\python.exe -m unittest -v test_charts
    .\.venv\Scripts\python.exe run.py 2024-01-05
    .\.venv\Scripts\python.exe run.py 2024-01-15

В Linux и macOS замени py -3.13 на python3.13, а путь к интерпретатору на .venv/bin/python. Сначала проходит один тест из шести. Остальные завершаются NotImplementedError. Меняй charts.py. Пока обе функции не готовы, запускай только нужную проверку.

В draw_load построй линии по day.index.hour в порядке mw и forecast. Подписи «Факт», «Прогноз». Различай и маркеры, и стиль линии. Оставь все 24 позиции, включая NaN. В draw_errors построй столбцы по известным error на их исходных часах, подпись «Ошибка». Сохрани знак, нулевые значения и проведи горизонтальную линию нуля. Оформление осей и сохранение PNG выполняет run.py. Используй даты из файла с 1 января по 25 февраля 2024.

Сдай charts.py, дополнительный тест, четыре PNG и report.md. Описание учебных изменений см. в SOURCE.md. Supported by National Energy SO Open Data
