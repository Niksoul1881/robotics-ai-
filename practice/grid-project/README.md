# Итог первого месяца. Прогноз на час

Python 3.13. Открой распакованную папку в VS Code. В PowerShell запусти

    py -3.13 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
    .\.venv\Scripts\python.exe -m unittest -v test_project

В Linux и macOS замени py -3.13 на python3.13 и путь к интерпретатору на .venv/bin/python. В начале проходит только test_calendar. Допиши solution.py, добавь собственный тест и добейся успешных проверок. Во всех функциях сохраняй исходную сетку, пока не рассчитаны лаги. Сравнение и три худшие ошибки считай только на общих часах. При пустом сравнении metrics поднимает ValueError. При равном модуле ошибки первым показывай более ранний час.

    .\.venv\Scripts\python.exe run.py validate

Заполни все поля ___ в decision.md. Сравнение идёт с повторением прошлого часа. Выбери один вариант из linear, lag_24, lag_168. Подставь его вместо linear ниже. Фиксация создаёт plan.json и проверяет код. До неё не открывай holdout.csv. В итоговом расчёте параметры модели по-прежнему обучаются только на первых восьми неделях.

    .\.venv\Scripts\python.exe run.py freeze --candidate linear
    .\.venv\Scripts\python.exe run.py final
    .\.venv\Scripts\python.exe run.py show

Файл result.json сохраняется один раз в данной папке. Для повторного чтения используй show. Это локальная договорённость для обучения. Исходные данные доступны в архиве. Сдай solution.py, test_project.py, decision.md, plan.json, result.json и report.md. Не передавай .venv.

## Происхождение данных

Supported by National Energy SO Open Data

NESO Historic Demand Data 2024, снимок 15 декабря 2026 года.
https://www.neso.energy/data-portal/historic-demand-data/historic_demand_data_2024
https://www.neso.energy/data-portal/neso-open-licence

Среднее ND в МВт за каждую пару соседних получасовых периодов одних суток. Метка начала часа в UTC. Первые 10 недель с 1 января по 10 марта включительно в winter.csv. Следующие две с 11 по 24 марта в holdout.csv. Переход на летнее время в этот интервал не входит. Хеши обеих частей с переводами строк LF сверяются в run.py.

SHA-256 годового CSV — fa7895b6e9ab5eb1b450949d969cb18ffeb6005359fc71c79c87e1c47e59cac6
Воспроизведение выборок автором из корня репозитория

    Invoke-WebRequest -Uri 'https://api.neso.energy/dataset/8f2fe0af-871c-488d-8bad-960426f24601/resource/f6d02c0f-957b-48cb-82ee-09003f2ba759/download/demanddata_2024.csv' -OutFile "$env:TEMP\neso-demand-2024.csv"
    py -3.13 scripts/neso_train.py "$env:TEMP\neso-demand-2024.csv" --development
    py -3.13 scripts/neso_train.py "$env:TEMP\neso-demand-2024.csv" --final
