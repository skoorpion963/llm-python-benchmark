# QA/AQA benchmark pilot для Kilo Code

Три фиксированных набора по 20 задач. Одна команда скиллу в Kilo запускает цикл:
подготовка → одна фоновая сессия → проверка → следующая задача → отчёт.
Оркестрирует модель. Скрипт `start` запускает только одну задачу и никогда
самостоятельно не переключается на следующую.

| Набор | Выборка | Проверка |
|---|---|---|
| TestGenEval Lite | 20 Python-файлов: 8 pytest, 2 pylint, 2 Sphinx, 1 seaborn, 1 astropy, 4 scikit-learn, 2 matplotlib | Официальный evaluator; full generation, all-tests-pass, coverage, опционально mutation |
| SWT-Bench Verified | 15 pytest, 4 requests, 1 Flask | Готовый Harbor-адаптер: тест воспроизводит ошибку и проходит после исправления |
| Terminal-Bench 2.0 | 20 задач на Git, логи, файлы, базы, сервисы и окружение | Исходные задания и проверяющие скрипты Harbor |

ID и ревизии находятся в `manifests/*.json`. Они выбраны до оценки моделей.
Это целевые подвыборки, не репрезентативные оценки всего бенчмарка. Скорость
конкретных заданий пока не измерена, поэтому наборы не расширены сверх 20.

## Установка на рабочем ПК

Нужны Linux или WSL2 (рекомендуется x86_64), Python 3.12, Git, uv, Docker Engine
и Compose v2. На macOS мост также работает, но исходные образы отдельных
бенчмарков могут требовать amd64/эмуляцию. На Windows запускайте скрипты из WSL,
а Kilo должен выполнять команды в том же окружении.

Из корня репозитория:

```sh
python3 external_benchmarks/setup.py
.venv-qa/bin/python -m external_benchmarks terminal-bench doctor
```

Используется отдельное `.venv-qa`: зависимости существующего бенчмарка не меняются.
Модели и OpenAI-совместимый endpoint уже настроены в Kilo. Скриптам ключи API не нужны.
Docker MCP полезен для проверки и диагностики, но не заменяет Docker CLI,
который вызывают Harbor и TestGenEval. При удалённом Docker bind-mount пути
должны быть доступны на сервере Docker; простого подключения MCP недостаточно.

Скиллы лежат в `.agents/skills/`, поддерживаемом современным Kilo. Для старого
расширения, использующего `.kilocode/skills/`:

```sh
python3 external_benchmarks/setup.py --legacy-kilo
```

Перезапустите/перезагрузите обнаружение скиллов в вашей версии Kilo.
Примеры **одного запроса оркестратору**:

```text
Используй run-testgeneval. Модель: <точный профиль DeepSeek FP8 в Kilo>.
Запуск: deepseek-fp8-testgen-01. Выполни все 20 задач последовательно в фоне и собери отчёт.

Используй run-swt-bench. Модель: <точный профиль DeepSeek FP8 в Kilo>.
Запуск: deepseek-fp8-swt-01. Выполни все 20 задач последовательно в фоне и собери отчёт.

Используй run-terminal-bench. Модель: <точный профиль Qwen Q6 в Kilo>.
Запуск: qwen-q6-terminal-01. Выполни все 20 задач последовательно в фоне и собери отчёт.
```

Способ создания фоновой сессии и переключения модели зависит от версии Kilo.
Внешний Python не управляет UI расширения: скилл использует доступные оркестратору
инструменты Kilo. Если нужную модель выбрать нельзя, запуск должен остановиться,
а не использовать модель родителя. Фактический профиль подтверждается оркестратором
и сохраняется вместе с ID сессии; независимой проверки профиля через API Kilo нет.

## Команды для каждого набора

Один интерфейс, три независимых входа: `testgeneval`, `swt-bench`, `terminal-bench`.
Полный протокол с командами — [KILO_WORKFLOW.md](KILO_WORKFLOW.md).
Также есть отдельные скрипты, принимающие те же операции без имени набора:

```sh
.venv-qa/bin/python external_benchmarks/run_testgeneval.py prepare
.venv-qa/bin/python external_benchmarks/run_swt_bench.py prepare
.venv-qa/bin/python external_benchmarks/run_terminal_bench.py prepare
```

```sh
.venv-qa/bin/python -m external_benchmarks testgeneval prepare
.venv-qa/bin/python -m external_benchmarks swt-bench prepare
.venv-qa/bin/python -m external_benchmarks terminal-bench prepare
```

`prepare` скачивает только выбранные task directories и нужный код/датасет,
проверяет Git blob SHA и хеши строк TestGenEval. Зависимости и Docker-образы
проектов могут занимать значительное место; загрузка образов происходит при запуске.

```sh
.venv-qa/bin/python -m external_benchmarks terminal-bench init --run qwen-terminal-01 --model 'qwen-q6'
.venv-qa/bin/python -m external_benchmarks terminal-bench start --run qwen-terminal-01
.venv-qa/bin/python -m external_benchmarks terminal-bench status --run qwen-terminal-01
```

`start` возвращает PID; далее оркестратор создаёт сессию Kilo по `handoff.md`.
Подготовка контейнера идёт до `awaiting_agent`. После привязки сессии агент
выполняет команды через `exec`, а родитель вызывает `finish` и ждёт проверки.
Блокировка между наборами не позволяет запустить вторую задачу до окончания первой.

По умолчанию: 20 минут на агента, 80 команд, одна попытка; mutation выключен.
Лимиты задаются только при `init`: `--agent-timeout`, `--max-commands`,
`--mutation` (TestGenEval). Для сравнения моделей используйте одинаковые лимиты.
При 60 задачах и двух моделях одни только максимальные агентные бюджеты составляют
40 часов; это верхняя граница бюджетов, не прогноз длительности, без сборки и проверки.

## Что сохраняется

```text
runs/external/<RUN>/
  config.json, manifest.json       неизменяемые параметры и выбранные ID
  tasks/<TASK>/
    handoff.md, worker.log         передача задания и диагностика процесса
    bridge/                       инструкция, привязка Kilo, команды и ответы
    harbor/                       штатные результаты и логи Harbor
    evaluation/                   native TestGenEval logs, если применимо
    predictions.jsonl             тесты TestGenEval в исходном формате
    result.json                   нормализованный результат одной задачи
  report.json, report.csv, report.md
```

Незавершённые задачи и ошибки инфраструктуры не превращаются в измеренный ноль.
Отчёт показывает долю успехов среди оценённых и нижнюю границу среди всех выбранных.
Результаты разных наборов не усредняются в один «общий балл».

## Особенности методики

- **TestGenEval:** задания/данные и scorer исходные, но генерация происходит
  агентом Kilo с shell-инструментом в минимальном контейнере, куда переданы только
  source и import hints. Это явно обозначенный **agentic file-only full** протокол,
  не исходный one-shot leaderboard. Агент сохраняет `/app/submission.py`; после
  завершения файл передаётся в официальный evaluator с зависимостями проекта.
  Эталонные тесты, патчи и baseline coverage в агентный контейнер не копируются.
  Интернет для получения решений/дополнительного исходного контекста запрещён
  протоколом; техническая блокировка сети в этом Docker-адаптере не заявляется.
- В TestGenEval проверяющий код фильтрует падающие тесты перед расчётом покрытия.
  Поэтому основной успех здесь — **прохождение всех нефильтрованных тестов**;
  filtered pass и coverage сохраняются отдельно. Отсутствующий mutation score —
  `null`/не измерен, а не ноль. Режим `--mutation` существенно увеличивает время.
- Host launcher TestGenEval заменён на передачу Docker argv без shell-склейки:
  в зафиксированной upstream-версии timeout передаётся позиционно в `ind`.
  Контейнерный entrypoint, test execution, фильтрация и метрики не меняются.
- SWT-Bench использует опубликованный Harbor-адаптер с его исходными ограничениями.
  В пилоте готовые образы/задания ещё нужно проверить на рабочем Docker;
  неуспех из-за окружения не следует объявлять ошибкой модели.
- Исходные Docker tags могут меняться независимо от Git. Сохраняйте образы между
  прогонами двух моделей; TestGenEval записывает RepoDigests использованного образа.
- Kilo работает на хосте: запрет чтения скрытых данных — протокол, а не защита
  от намеренно нарушающего его агента. Не давайте дочерним сессиям скрытые файлы
  и историю родителя. Токены/стоимость Kilo мосту неизвестны и не выдумываются.
- Скилл не прекращает сессию расширения при timeout автоматически: это обязанность
  оркестратора. Контейнерный доступ после завершения блокируется; следующий агент
  запускается только после прекращения предыдущей сессии и проверки.

## Проверки реализации

Проверено локально 15 декабря 2026 года: 12 тестов управления запуском,
настоящий Docker smoke с Harbor и отдельный фоновый цикл
`start → bind → exec → finish → report`. Отсутствие submission в последнем
цикле корректно дало неуспех задачи без ошибки инфраструктуры.
Официальный TestGenEval evaluator проверен на первом выбранном задании с
эталонным тестовым файлом: все тесты прошли, coverage — 92,06349%.
Это технические проверки, не результаты оцениваемых моделей.
Полные прогоны SWT-Bench/Terminal-Bench и интеграция с вашим расширением Kilo
ещё не проверены; их нужно выполнить на рабочем ПК.

```sh
uv pip install --python .venv-qa/bin/python pytest==8.4.1 pytest-asyncio==1.1.0
.venv-qa/bin/python -m pytest external_benchmarks/tests -q
```

Основные тесты используют подставное окружение, не вызывают модели. Docker smoke
проверяет настоящий Harbor/контейнер без LLM и не считается результатом бенчмарка.

```sh
QA_BENCH_DOCKER=1 .venv-qa/bin/python -m pytest external_benchmarks/tests/test_docker_smoke.py -q
```

## Источники

- [TestGenEval](https://github.com/facebookresearch/testgeneval) и
  [TestGenEval Lite dataset](https://huggingface.co/datasets/kjain14/testgenevallite).
  Upstream указывает CC-BY-NC для большей части кода; сторонние файлы могут иметь
  другие лицензии. Здесь сохраняются ссылки и манифесты, датасет скачивается отдельно.
- [SWT-Bench](https://swtbench.com/),
  [Harbor adapter](https://github.com/harbor-framework/harbor/tree/main/adapters/swtbench).
- [Terminal-Bench 2](https://github.com/laude-institute/terminal-bench-2),
  [Harbor](https://github.com/harbor-framework/harbor).
- [Kilo skills](https://kilo.ai/docs/customize/skills).
