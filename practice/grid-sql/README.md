# Проверка часов в SQLite

Открой папку в VS Code. Нужен Python 3.13 со стандартным sqlite3. Запусти py -3.13 check.py в PowerShell либо python3.13 check.py в Linux или macOS. До начала работы проходит 1/7. Меняй audit.sql, свой тест сохрани отдельно в extra.py. Заполни report.md.

hours(ts) содержит уникальные начала ожидаемых часов в UTC. readings(ts, mw) может содержать повторы и NULL. Один запрос должен вернуть только проблемные часы календаря в порядке возрастания времени. Поля результата — ts, n_rows (все полученные записи), n_values (из них с числом). Ноль допустим. Любая кратность, отличная от единицы, или отсутствие числа при одной записи требуют проверки. Записи вне календаря игнорируй.

## Источник

Supported by National Energy SO Open Data

NESO, Historic Demand Data 2024
https://www.neso.energy/data-portal/historic-demand-data/historic_demand_data_2024
https://www.neso.energy/data-portal/neso-open-licence

Исходный снимок получен 15 декабря 2026 года. Годовой CSV нужен только для воспроизведения выборки автором курса. Для занятия работай с readings.csv, чтобы не открывать финальные недели.

SHA-256 исходного CSV — fa7895b6e9ab5eb1b450949d969cb18ffeb6005359fc71c79c87e1c47e59cac6

Из корня репозитория в PowerShell можно повторить подготовку. Команда Python проверит версию по хешу и перезапишет только учебную копию readings.csv.

    Invoke-WebRequest -Uri 'https://api.neso.energy/dataset/8f2fe0af-871c-488d-8bad-960426f24601/resource/f6d02c0f-957b-48cb-82ee-09003f2ba759/download/demanddata_2024.csv' -OutFile "$env:TEMP\neso-demand-2024.csv"
    py -3.13 scripts/neso_train.py "$env:TEMP\neso-demand-2024.csv"

Показатель ND в МВт. Учебная переработка первых восьми недель с 1 января по 25 февраля 2024 включительно. Два равных получасовых периода усреднены, время указывает начало часа UTC. В копию намеренно внесены пропуск, повтор и пустая ячейка. Это не сбои NESO. Не используй этот файл как эталонный ряд для обучения модели. Скрипт воспроизведения в репозитории курса — scripts/neso_train.py.
