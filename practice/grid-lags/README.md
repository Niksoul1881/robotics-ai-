# Неделя 3. Сравнение на общих часах

Открой папку в VS Code. В PowerShell выполни команды по одной.

    py -3.13 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
    .\.venv\Scripts\python.exe compare.py
    .\.venv\Scripts\python.exe -m unittest -v test_compare
    .\.venv\Scripts\python.exe plots.py
    .\.venv\Scripts\python.exe -m unittest -v test_transfer

Linux и macOS — используй python3.13 и .venv/bin/python. Эталон выводит 1176 обучающих и 336 проверочных строк. Должны пройти семь тестов. Скрипт plots.py пишет пять SVG в figures. В отдельной самостоятельной части три теста сначала завершаются NotImplementedError.

Дополни transfer.py. Для каждого дня с общими часами верни MAE повтора предыдущего часа минус MAE линейной модели. Оставляй часы, где есть факт и все четыре прогноза. Нужна серия с индексом начала суток UTC по возрастанию. Не округляй. Добавь свой тест. Сдай transfer.py, дополненный test_transfer.py и report.md.

## Источник

Supported by National Energy SO Open Data

NESO Historic Demand Data 2024, загружено 15 декабря 2026 года.
https://www.neso.energy/data-portal/historic-demand-data/historic_demand_data_2024
https://www.neso.energy/data-portal/neso-open-licence

Почасовые средние двух равных получасовых периодов ND, МВт. Первые десять недель, 01.01–10.03.2024 включительно. Начало интервала в UTC. Восемь недель обучения, затем две для сравнения. Использована исходная версия без учебных повреждений второй недели. Итоговый период не включён.

SHA-256 годового CSV — fa7895b6e9ab5eb1b450949d969cb18ffeb6005359fc71c79c87e1c47e59cac6
SHA-256 winter.csv с переводами строк LF — a2769e993bb86548ab5f80252480cbf0a2b05e53ded0936313eecbc934fa3d57

Воспроизведение автором из корня репозитория курса. Для занятий достаточно winter.csv, не открывай будущие даты.

    Invoke-WebRequest -Uri 'https://api.neso.energy/dataset/8f2fe0af-871c-488d-8bad-960426f24601/resource/f6d02c0f-957b-48cb-82ee-09003f2ba759/download/demanddata_2024.csv' -OutFile "$env:TEMP\neso-demand-2024.csv"
    py -3.13 scripts/neso_train.py "$env:TEMP\neso-demand-2024.csv" --development
