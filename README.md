<p align="center">
  <img src="docs/voiceflow-banner.svg" alt="ZeTer VoiceFlow — local speech to text" width="100%">
</p>

<h1 align="center">ZeTer VoiceFlow</h1>
<p align="center"><strong>Говорите. Диктуйте. Создавайте.</strong><br>
Локальный голосовой ввод и интеллектуальная обработка текста для Windows.</p>

<p align="center">
  <strong>Русский</strong> · <a href="README_EN.md">English</a>
</p>

<p align="center">
  <a href="https://github.com/zeter1/ZeTer-VoiceFlow/releases"><img src="https://img.shields.io/badge/Скачать%20для%20Windows-2563eb?style=for-the-badge&logo=windows&logoColor=white" alt="Скачать для Windows"></a>
  <a href="https://dkoles.com/"><img src="https://img.shields.io/badge/Сайт%20автора-334155?style=for-the-badge&logo=googlechrome&logoColor=white" alt="Сайт автора"></a>
</p>

<p align="center">
  <a href="https://github.com/zeter1/ZeTer-VoiceFlow/releases"><img alt="Релиз" src="https://img.shields.io/github/v/release/zeter1/ZeTer-VoiceFlow?style=flat-square&color=2563eb"></a>
  <a href="https://github.com/zeter1/ZeTer-VoiceFlow/releases"><img alt="Скачивания" src="https://img.shields.io/github/downloads/zeter1/ZeTer-VoiceFlow/total?style=flat-square&color=0891b2"></a>
  <a href="https://github.com/zeter1/ZeTer-VoiceFlow/actions"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/zeter1/ZeTer-VoiceFlow/python-check.yml?branch=main&style=flat-square"></a>
  <a href="https://github.com/zeter1/ZeTer-VoiceFlow/commits/main"><img alt="Обновление" src="https://img.shields.io/github/last-commit/zeter1/ZeTer-VoiceFlow/main?style=flat-square&color=64748b"></a>
  <a href="https://github.com/zeter1/ZeTer-VoiceFlow"><img alt="Размер репозитория" src="https://img.shields.io/github/repo-size/zeter1/ZeTer-VoiceFlow?style=flat-square"></a>
  <a href="https://github.com/zeter1/ZeTer-VoiceFlow/stargazers"><img alt="Звёзды" src="https://img.shields.io/github/stars/zeter1/ZeTer-VoiceFlow?style=flat-square"></a>
  <img alt="Windows x64" src="https://img.shields.io/badge/Windows-x64-0078D4?style=flat-square&logo=windows">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.11--3.13-3776AB?style=flat-square&logo=python&logoColor=white">
  <img alt="Offline" src="https://img.shields.io/badge/Recognition-Offline-15803d?style=flat-square">
</p>

---

## О программе

**ZeTer VoiceFlow** превращает речь в текст непосредственно на компьютере. Диктуйте сообщения, документы, статьи или промпты для AI-агентов, не переключаясь на отдельный сервис распознавания. Программа использует два семейства локальных моделей — Whisper и GigaAM — и может вставлять текст в поддерживаемые поля Windows либо создавать черновик в собственном редакторе.

После установки модели распознавание не требует постоянного интернета, облачного аккаунта или ключа OpenAI API. 

## Содержание

[Скачать](#скачать) · [Возможности](#возможности) · [Интерфейс](#интерфейс) · [Модели](#модели-распознавания) · [Первый запуск](#первый-запуск) · [Режимы работы](#режимы-работы) · [FAQ](#faq) · [Разработка](#разработка)

## Скачать

<p align="center"><a href="https://github.com/zeter1/ZeTer-VoiceFlow/releases"><img src="https://img.shields.io/badge/Скачать%20ZeTer%20VoiceFlow-Windows%20x64-2563eb?style=for-the-badge&logo=windows&logoColor=white" alt="Скачать ZeTer VoiceFlow"></a></p>

| Параметр | Описание |
|---|---|
| Платформа | Windows x64 |
| Формат | Portable ZIP |
| Архив | `ZeTer-VoiceFlow-Windows-x64.zip` |
| Запуск | `ZeTer VoiceFlow.exe` |
| Контрольная сумма | SHA-256 публикуется рядом с архивом |
| Версии | [Все стабильные и предыдущие релизы](https://github.com/zeter1/ZeTer-VoiceFlow/releases) |

Откройте [страницу Releases](https://github.com/zeter1/ZeTer-VoiceFlow/releases), выберите актуальный стабильный релиз и скачайте ZIP из раздела Assets. Распакуйте архив полностью: EXE должен находиться рядом с папкой `_internal`. Отдельная установка Python не нужна. Для главного окна необходим Microsoft Edge WebView2 Runtime, а модели распознавания устанавливаются отдельно.

## Возможности

| Функция | Что она даёт |
|---|---|
| 🎙️ Голосовой ввод | Диктовка в активное поле или в черновик программы |
| 🧠 Два движка, восемь моделей | Шесть моделей Whisper и две GigaAM, локальная установка и проверка |
| ⚡ CPU и NVIDIA CUDA | Работа без дискретной видеокарты или ускорение Whisper на совместимой GPU |
| ⌨️ Горячие клавиши | Два нажатия либо удержание, настройка сочетания |
| 📝 Редактор | Семь стилей, сравнение исходника и правок, поиск, замена и TXT |
| 📚 Словарь и шаблоны | Пользовательские замены, голосовые шаблоны, списки |
| 🎛️ Голосовые команды | Пунктуация, редактирование и защищённые клавиатурные действия |
| ✨ Локальная Ollama | Необязательная дополнительная обработка текста при наличии локальной модели |
| 🪟 Интеграция с Windows | Трей, компактный режим, автозапуск, профили приложений |
| 🔒 Конфиденциальность | Локальное распознавание, история выключена по умолчанию |

## Интерфейс

Семь реальных скриншотов программы с демонстрационными данными. Изображения расположены в одну колонку; нажмите на любое для просмотра оригинала.

### 1. Диктовка

Основное окно: микрофон, режим записи, распознавание и подготовка черновика.

<p align="center"><img src="docs/Screenshots/01-dictation.png" alt="Диктовка" width="100%"></p>

### 2. Редактор текста

Исходный текст и правки, стили, поиск, замена и экспорт.

<p align="center"><img src="docs/Screenshots/02-editor.png" alt="Редактор текста" width="100%"></p>

### 3. Модели распознавания

Каталог Whisper и GigaAM, установка моделей, проверка и измерение скорости.

<p align="center"><img src="docs/Screenshots/03-models.png" alt="Модели распознавания" width="100%"></p>

### 4. Словарь

Пользовательские замены для имён, терминов и сложных слов.

<p align="center"><img src="docs/Screenshots/04-dictionary.png" alt="Словарь" width="100%"></p>

### 5. Голосовые команды

Управление пунктуацией, переносами и действиями клавиатуры.

<p align="center"><img src="docs/Screenshots/05-commands.png" alt="Голосовые команды" width="100%"></p>

### 6. Компактный режим

Панель с таймером, индикатором звука и целью ввода.

<p align="center"><img src="docs/Screenshots/06-compact.png" alt="Компактный режим" width="100%"></p>

### 7. Настройки

Микрофон, горячие клавиши, режимы записи и доставки текста.

<p align="center"><img src="docs/Screenshots/07-settings.png" alt="Настройки" width="100%"></p>

## Как это работает

`Микрофон → Whisper / GigaAM → обработка текста → проверка цели → редактор или активное поле Windows`

Программа захватывает звук, локально распознаёт речь, применяет настройки текста, словарь и команды, затем подготавливает результат к вставке. При режиме вставки по паузам подтверждённые фрагменты отправляются во время диктовки; уже отправленный текст не должен дублироваться при остановке.

## Модели распознавания

| Движок | Языки | Устройство | Когда попробовать |
|---|---|---|---|
| Whisper | Многоязычный | CPU / NVIDIA CUDA | Разные языки, выбор размера и качества |
| [GigaAM v3](https://huggingface.co/istupakov/gigaam-v3-onnx) | Русский | CPU, ONNX INT8 | Русская диктовка; загрузка около 226 МБ |
| [GigaAM v4](https://huggingface.co/istupakov/gigaam-v4-onnx) | Русский и английский | CPU, ONNX INT8 | Диктовка на CPU; загрузка около 253 МБ |

**Whisper:** `tiny`, `base`, `small`, `medium`, `large-v3`, `large-v3-turbo`.

| Сценарий | Рекомендация для начала |
|---|---|
| Слабый CPU | Whisper tiny/base; для русского сравните с GigaAM |
| Русская речь без NVIDIA | GigaAM v4, затем v3 или Whisper small для сравнения |
| Производительный CPU | Whisper small или GigaAM, по результатам замера |
| NVIDIA GPU | Whisper в автоматическом режиме; medium или large-v3 при достаточной памяти |

Каталог моделей позволяет установить модель, отменить загрузку, проверить файлы и измерить скорость на встроенной тестовой записи. Профили «Быстрее», «Баланс» и «Точнее» относятся к Whisper. При проблемах CUDA в авторежиме возможен переход на CPU; при пустых ответах или повторах можно попробовать INT8 + FP32. Фактическая задержка зависит от устройства, модели, пауз и целевого приложения. GigaAM — модели Сбера в ONNX-представлении от istupakov; аккаунт GigaChat не нужен.

## Для кого

| Сценарий | Пример |
|---|---|
| Разработка и вайбкодинг | Диктовка задач и промптов для ChatGPT, Codex и других инструментов |
| Работа с документами | Письма, заметки, отчёты и черновики |
| Создание контента | Статьи, сценарии и публикации |
| Повседневное общение | Сообщения в браузере и мессенджерах |

## Системные требования

| Компонент | Требования |
|---|---|
| ОС | Windows x64, совместимая с WebView2 Runtime |
| Микрофон | Рабочее устройство ввода с разрешением Windows |
| Интерфейс | Microsoft Edge WebView2 Runtime |
| Процессор | CPU-режим работает без NVIDIA; скорость зависит от модели |
| Видеокарта | Необязательна; для CUDA нужны совместимые NVIDIA, драйвер и CUDA/cuDNN |
| Диск и интернет | Место для архива, распакованных файлов и выбранных моделей; интернет для их установки |
| Python | Только для запуска из исходников: x64 Python 3.11–3.13 |

Точные минимальные RAM/VRAM и гарантированная скорость не заявляются: они зависят от выбранной модели и оборудования.

## Первый запуск

1. Скачайте ZIP со [страницы Releases](https://github.com/zeter1/ZeTer-VoiceFlow/releases) и распакуйте полностью.
2. Запустите `ZeTer VoiceFlow.exe`.
3. В настройках выберите микрофон и проверьте уровень сигнала.
4. Откройте «Модели распознавания», установите подходящую модель, дождитесь проверки файлов и выберите её.
5. Для начала используйте «Два нажатия» и «По паузам во время речи». Поставьте курсор в нужное поле.
6. Нажмите **Ctrl + Shift + Пробел** (по умолчанию для новой конфигурации), произнесите фразу, сделайте короткую паузу и продолжайте.
7. Повторно нажмите сочетание для завершения. Кнопка записи в главном окне предназначена для создания черновика.

## Режимы работы

| Настройка | Поведение |
|---|---|
| Два нажатия | Одно нажатие начинает запись, второе завершает |
| Удержание | Запись до отпускания клавиш, результат после отпускания |
| По паузам | Вставка стабильных фрагментов во время речи |
| Готовая фраза | Вставка результата после остановки |
| Пауза до возврата | Вставка приостанавливается при смене цели; значение по умолчанию для новых настроек |
| Следовать за курсором | Последующие фразы могут направляться в новое поле; переключайтесь после появления предыдущей |
| Обычный · Ctrl + V | Использует буфер обмена Windows; в нём может остаться последняя фраза |
| Печатать без буфера | Альтернатива для коротких строк; совместимость зависит от приложения |

При задержке или смене окна невставленную фразу можно восстановить вручную через «Скопировать фразу».

### Голосовые команды

Поддерживаются точка, запятая, вопросительный и восклицательный знаки, новая строка и абзац, пробел и Tab, Backspace, удаление слова, отмена, выделение всего, копирование, вставка, сохранение, перемещение курсора и очистка строки или поля. Для клавиатурных действий по умолчанию используется слово «команда». Проверьте распознавание конкретного действия в разделе «Команды».

### Редактор и Ollama

Сравнивайте исходный текст с правками, выбирайте стиль, используйте профили для приложений, словарь, голосовые шаблоны и поиск с заменой. Экспорт доступен в TXT. Дополнительная обработка через локальную Ollama необязательна и требует отдельно настроенной локальной модели. Историю можно включить и настроить срок хранения.

## Конфиденциальность

- Основное распознавание выполняется локально после установки модели; ключ OpenAI API не требуется.
- Аудио диктовки обрабатывается в памяти; история изначально выключена.
- Настройки и рабочие логи хранятся на компьютере. Новые журналы исключают содержание диктовки.
- Обычная вставка может изменить буфер обмена Windows; при необходимости используйте альтернативный режим.
- Перед отправкой диагностики проверьте файлы на наличие приватных данных. Подробнее: [SECURITY.md](SECURITY.md).

## FAQ

<details>
<summary><strong>Нужен ли интернет для диктовки?</strong></summary>

После установки модели распознавание работает локально. Интернет необходим для первоначальной установки моделей и получения обновлений.

</details>
<details>
<summary><strong>Нужна ли видеокарта NVIDIA?</strong></summary>

Нет. Whisper и GigaAM поддерживают CPU; CUDA — дополнительное ускорение Whisper.

</details>
<details>
<summary><strong>Почему текст не появился в другом окне?</strong></summary>

Проверьте режим смены цели и совместимость поля ввода. По умолчанию новая конфигурация ставит вставку на паузу. Невставленный фрагмент можно скопировать вручную.

</details>
<details>
<summary><strong>Почему не запускается главное окно?</strong></summary>

Проверьте, что архив распакован целиком, папка _internal находится рядом с EXE и установлен WebView2 Runtime.

</details>
<details>
<summary><strong>Где настройки и диагностика?</strong></summary>

Настройки: `voiceflow_settings/settings.json`. Логи: `Логи проблем/run_YYYY-MM-DD_HH-MM-SS_PID/`. Последний запуск: `Логи проблем/_last_run/`. Старая папка voiceflow_logs не удаляется автоматически.

</details>

## Разработка

**Технологии:** Python, faster-whisper / CTranslate2, GigaAM / ONNX Runtime, WebView2, Windows API, PyInstaller и GitHub Actions.

<details>
<summary><strong>Запуск из исходников</strong></summary>

Для Windows установите Python x64 3.11–3.13 и WebView2 Runtime.

```powershell
git clone https://github.com/zeter1/ZeTer-VoiceFlow.git
cd ZeTer-VoiceFlow
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip setuptools wheel
py -m pip install -r requirements.txt
py voiceflow.py
```

Для CUDA потребуется совместимое окружение NVIDIA. Модели устанавливаются через каталог программы.

</details>
<details>
<summary><strong>Архитектура и проверка</strong></summary>

Тонкий entrypoint `voiceflow.py` передаёт управление модульному приложению: захват аудио, headless session controller, realtime worker, типизированная очередь, обработка текста и delivery ports. Windows-адаптеры изолированы от тестируемого ядра. Подробности — в [архитектуре](docs/ARCHITECTURE.md).

```powershell
python -m compileall -q voiceflow.py voiceflow_app tests
python -m unittest discover -s tests -v
```

CI проверяет компиляцию и автономные регрессионные контракты. При сборке пакета выполняются PyInstaller и packaged self-test. Проверки CI не заменяют реальный тест микрофона, физических горячих клавиш, трея, CUDA и вставки в сторонние приложения под Windows.

</details>

## Документация и поддержка

- [Архитектура](docs/ARCHITECTURE.md)
- [Разработка и проверка](docs/DEVELOPMENT.md)
- [Карта проекта для AI/Codex](docs/AI_CONTEXT.md)
- [Правила для AI-агентов](AGENTS.md)
- [Границы импортов](docs/IMPORT_BOUNDARIES.md)
- [Жизненный цикл сессии](docs/APPLICATION_SESSION.md)
- [Контракты сервисов](docs/SERVICE_CONTRACTS.md)
- [Потоковое распознавание](docs/REALTIME_PIPELINE.md)
- [Подготовка текста к вставке](docs/REALTIME_TEXT_COMMIT.md)
- [Порты доставки](docs/DELIVERY_PORTS.md)
- [Безопасность](SECURITY.md)
- [Поддержка](SUPPORT.md)
- [История изменений](CHANGELOG.md)
- [Примечания к сборке (RU)](RELEASE_NOTES_RU.md)

Проблемы и предложения: [GitHub Issues](https://github.com/zeter1/ZeTer-VoiceFlow/issues).

## Автор и лицензия

**Дмитрий Колесниченко · ZeTer**

### Контакты и социальные сети

**Связаться со мной**

[Сайт и портфолио](https://dkoles.com/) · [Email](mailto:zeter11@gmail.com) · [Telegram](https://t.me/zeter1) · [LinkedIn](https://www.linkedin.com/in/zeter/) · [GitHub](https://github.com/zeter1)

**Социальные сети**

[Facebook](https://www.facebook.com/zeter1) · [VK](https://vk.ru/zeter1) · [Instagram](https://www.instagram.com/zeter1992/) · [TenChat](https://tenchat.ru/zeter) · [X](https://x.com/zeter1) · [Threads](https://www.threads.com/@zeter1992) · [OK](https://ok.ru/zeter1) · [Telegram-группа](https://t.me/zeterchat)

[Релизы программы](https://github.com/zeter1/ZeTer-VoiceFlow/releases)

### Лицензия

Проект не распространяется по открытой лицензии. Исходный код опубликован для портфолио, ознакомления и code review. Лицензии сторонних компонентов сохраняют силу.

<p align="center"><strong>ZeTer VoiceFlow — голос становится текстом.</strong></p>
