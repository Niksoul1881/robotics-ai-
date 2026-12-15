# Учебный детектор визуальных дефектов

[Карточка проекта: доказательства и ограничения](PROJECT-CARD.md)

[Проверочный лист передачи](HANDOFF.md)

Короткая живая демонстрация для защиты: `python -B projects/visual-defect/demo.py`. Она сама запускает локальный API, показывает норму, верную тревогу, известный краевой пропуск и отказ на неверном кадре.

Стартовая версия второго проекта курса. Требуется только Python 3.10+.

```powershell
python projects/visual-defect/verify.py
```

- `detector.py` — валидация кадра, нормализация и ручной детектор.
- `detector.json` — версия формата, идентификатор поведения и порог.
- `fixtures.json` — эталонные кадры 7×7, баллы, ожидаемые решения версии и истинные метки.
- `verify.py` — проверка эталонов, границы порога, отказов и отката конфигурации.

Краевая царапина и шумный пиксель фиксируют известные ошибки, а не требования к точности.

## Локальный HTTP API

```powershell
python -B projects/visual-defect/api.py
```

Сервер по умолчанию слушает только `127.0.0.1:8000`. Его можно остановить Ctrl+C.
`GET /health` возвращает состояние и версию. `POST /predict` принимает JSON-объект с полем `pixels` (матрица 7×7 целых яркостей 0..255).
Успешный ответ содержит `model`, `score` и `label`. Ошибка входа не содержит метки.

```powershell
python -B projects/visual-defect/verify_http.py
```

Проверка сама запускает локальный сервер на свободном порту и закрывает его.

Формальный контракт описан в `openapi.json`. Чтобы сверить описанные ответы с работающим сервером, запусти `python -B projects/visual-defect/verify_contract.py`.

Когда API запущен, отправь пример кадра клиентом:

```powershell
python -B projects/visual-defect/client.py projects/visual-defect/example-frame.json
```

Для самостоятельной проверки клиента без ручного запуска сервера используй `python -B projects/visual-defect/verify_client.py`.

Для сквозной проверки именно команд запуска сервера и клиента выполни `python -B projects/visual-defect/verify_smoke.py`. Она проверяет stdout, код выхода и завершение дочернего сервера.

Перед упаковкой проверь все уровни одной командой:

```powershell
python -B projects/visual-defect/verify_all.py
python -B projects/visual-defect/verify_all.py --stage http-contract
```

Вторая команда повторяет только выбранный уровень и печатает подробный отчёт. Первая останавливается на первом сбое и не считает непроверенные уровни успешными.

## Локальный запуск в Docker

```powershell
docker build -t visual-defect-course:local projects/visual-defect
docker run --rm -p 127.0.0.1:8001:8000 visual-defect-course:local
```

Во втором терминале проверь прогноз:

```powershell
python -B projects/visual-defect/client.py projects/visual-defect/example-frame.json --port 8001
```

Останови контейнер Ctrl+C в терминале с `docker run`. Порт публикуется для локальной работы, а клиент и проверочные данные остаются на хосте.

После сборки запусти `python -B projects/visual-defect/verify_container.py`. Проверка временно запускает образ на свободном локальном порту, ждёт `/health`, сверяет эталоны и отказ, затем проверяет код остановки и удаляет свой контейнер.

Чтобы записать сведения о локальном образе и сверить три рабочих файла с текущим исходником, запусти `python -B projects/visual-defect/image_report.py`. Команда выводит JSON с ID образа, платформой, подписью базового образа из Dockerfile и контрольными суммами файлов. Для краткого вывода добавь `--summary`. Это не аттестация происхождения образа.

## Репетиция переключения и отката

```powershell
docker build -t visual-defect-course:local projects/visual-defect
docker build -t visual-defect-course:candidate --build-arg DETECTOR_CONFIG=detector-candidate.json projects/visual-defect
python -B projects/visual-defect/verify_rollback.py
```

Кандидат специально поднимает порог. Скрипт запускает оба образа по ID на временных локальных портах и меняет адрес только своего тестового клиента. Внешнего маршрутизатора и выкладки нет. Оба тестовых контейнера удаляются.

Полную локальную репетицию можно запустить командой `python -B projects/visual-defect/verify_docker_release.py`. Она собирает оба образа, проверяет их файлы, тестирует API и остановку базовой версии, затем репетирует переключение. Образы остаются локально, тестовые контейнеры удаляются. Успех репетиции не означает одобрение кандидата для производства.

## Журнал запросов

Добавь `--log-requests` к запуску `api.py`, чтобы печатать JSON-событие после прикладного ответа. Событие не содержит пикселей, тела запроса или произвольного пути. Проверка: `python -B projects/visual-defect/verify_logs.py`.

Сводка выбранного окна: `python -B projects/visual-defect/metrics_window.py projects/visual-defect/example-events.jsonl`. Вход — только строки событий JSONL, без строки запуска сервера. Сводка разделяет версии, отказы и тревоги. Она не рассчитывает качество без истинных меток.

Два непересекающихся окна можно сравнить командой `python -B projects/visual-defect/compare_windows.py projects/visual-defect/window-base.jsonl projects/visual-defect/window-current.jsonl`. Учебный сигнал означает, что стоит проверить состав входов и качество с метками, а не что модель автоматически сломалась.

Учебный аудит запоздавших меток: `python -B projects/visual-defect/quality_audit.py projects/visual-defect/window-current.jsonl projects/visual-defect/example-labels.csv --as-of 3`. CSV здесь имитирует внешнюю проверку с уже сопоставленными ID запросов. Это офлайн-пример, API не собирает метки осмотра.

Разбор учебного инцидента: `python -B projects/visual-defect/incident_replay.py --as-of 3`. Для сравнения повтори с `--as-of 1`. Команда читает сохранённые данные и не меняет конфигурацию детектора.

## Повтор из чистого снимка

`python -B projects/visual-defect/verify_snapshot.py --revision HEAD` экспортирует папку проекта из коммита, запускает проверки в отдельном временном каталоге и удаляет экспорт. Грязная рабочая папка, незакоммиченные файлы и Python-пакеты пользователя не нужны. Используются установленный Git и текущий интерпретатор Python. Docker отдельно проверяется командой `verify_docker_release.py`.
