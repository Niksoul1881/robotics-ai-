# Что предсказывает предыдущая строка?

В распакованной папке открой терминал VS Code. В Windows выполни по очереди

    py -3.13 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
    .\.venv\Scripts\python.exe hourly.py
    .\.venv\Scripts\python.exe -m unittest -v test_hourly
    .\.venv\Scripts\python.exe plots.py
    .\.venv\Scripts\python.exe -m unittest -v test_transfer

На Linux и macOS используй python3.13 и .venv/bin/python. Эталонный разбор из текста даёт 1337 проверяемых пар и восемь успешных тестов. В самостоятельной части изначально три ошибки NotImplementedError. Заполни transfer.py, создай свой четвёртый тест, заполни report.md. Папку .venv не сдавай.

Данные и условия воспроизведения см. SOURCE.md. Это изменённая учебная выборка NESO. Supported by National Energy SO Open Data
