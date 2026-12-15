# Неделя 3. Проверка прошлого

В распакованной папке открой терминал VS Code. Скопируй команды по очереди. Нужен Python 3.13.

    py -3.13 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
    .\.venv\Scripts\python.exe -m unittest -v test_checker
    .\.venv\Scripts\python.exe checker.py

Linux и macOS — используй python3.13 и .venv/bin/python. Из восьми проверок исходно проходит только проверка календаря. Допиши first_change в checker.py. Сохрани models.py без правок. Исправленные версии положи в отдельный fixed.py и добавь к ним свой тест. Нужны checker.py, fixed.py, тесты и report.md.

Функция predict принимает почасовую серию и возвращает серию прогнозов с полным проверочным индексом. На входе first_change момент at из проверочной части. Сравни исходный расчёт с расчётом после прибавления 5000 МВт ко всем измерениям с at включительно. Исходный ряд должен остаться неизменным. Проверь оба индекса, при несовпадении подними ValueError. Ищи первую изменившуюся метку до at включительно. Если её нет, верни None. Для близости используй np.isclose с rtol=0, atol=1e-8 и equal_nan=True.

Здесь используются те же данные первых десяти недель, что в главе о лагах. См. раздел «Источник» в SOURCE.md. Финальные даты в комплект не входят. Supported by National Energy SO Open Data
