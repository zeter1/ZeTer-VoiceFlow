# История изменений ZeTer-VoiceFlow

<!-- changelog-contract:v1 -->

Единственный журнал проекта. Старые сведения описывают свою версию. [Правила будущих записей](docs/CHANGELOG_GUIDE.md) · [Первоначальный текст](https://github.com/zeter1/ZeTer-VoiceFlow/blob/36566433b0f62719bf7e1719064a1b7556deb4cf/CHANGELOG.md).

**Крупные этапы развития:** Сентябрь 2026: автономная сборка и последовательное разделение компонентов диктовки. Декабрь: локальные GigaAM и Whisper, современный интерфейс WebView2, диктовка по паузам, безопасная вставка в выбранное окно, улучшение пунктуации и панели записи. Номера архитектурных этапов не являются версиями EXE.

## 2026-12-26T13:00:51+03:00 — ZeTer VoiceFlow · Настройки и панель диктовки

**Причина и результат:** Случайный щелчок по строке настройки мог открыть список или изменить значение; панель записи должна появляться там, где пользователь её оставил. Исправления делают настройку и запись предсказуемее.

- Щелчки по пояснениям и пустому месту в строке больше не открывают список и не меняют настройку. Для выбора нажмите на само поле.
- В 64-разрядной Windows мини-панель записи появляется в сохранённой позиции и учитывает режим «Поверх окон». При отказе Windows программа использует запасной способ размещения окна.
- Проверены 178 автономных тестов, 17 самопроверок исходников и 31 шаг WebView2 с тестовым вводом, включая имитацию F10 при скрытом главном окне. В Chromium проверены 25 щелчков вне полей при двух размерах окна.

## 2026-12-26T11:32:54+03:00 — ZeTer VoiceFlow · Диктовка и вставка текста

**Причина и результат:** При остановке микрофона, смене приложения или обработке пунктуации нельзя терять последние слова, вставлять лишние знаки или выполнять неполную голосовую команду.

- При сбое остановки микрофона программа дочитывает сохранённый звук. Последняя фраза остаётся в черновике, команды из неё не выполняются.
- При удалении повторов сохраняются слова после названий с дефисом и чисел. В версиях, времени и десятичных дробях больше не появляются лишние пробелы.
- Фильтр шума учитывает фразу целиком и стиль активного приложения. При переходе между приложениями режим «Дословно» сохраняет исходные слова.
- Перед записью и проверкой звука программа заново находит выбранный микрофон. При неоднозначном выборе или ошибке получения списка захват не начинается.
- Произнесённый вместе с текстом знак заменяет автоматическую пунктуацию. В редактор и внешнее поле попадает один знак.
- Разделитель между фрагментами определяется перед вставкой следующей части. Учитываются шаблоны, пробелы, переносы строк, неудачные вставки и смена поля.
- В режиме «Общение» пауза больше не возвращает убранную точку. Явная команда «точка» сохраняется.
- При сбое LanguageTool текст остаётся в редакторе и появляется предупреждение. Для повторной попытки достаточно нажать «Обработать».
- Проверены 178 автономных тестов, 17 встроенных проверок исходников и 27 шагов WebView2 с тестовым вводом. Контрольные записи распознаны на Whisper base (CPU и CUDA) и GigaAM v4 (CPU).

## 2026-12-26T11:02:01+03:00 — ZeTer VoiceFlow · Навигация и разделение модулей

**Причина и результат:** Разделение логики моделей, истории и обработки фрагментов помогает находить и проверять отдельные причины ошибок, не меняя произвольно соседние функции.

- Обновлены карта задач и схема диктовки. Добавлена проверка ссылок, методов и тестов в документации.
- Разделены управление моделями, фоновые задачи, история, правила обработки текста и сценарии WebView2. Обработка фрагмента записи разбита на отдельные шаги.
- Перегруппированы тесты. Добавлены проверки повторной обработки звука, границ фрагмента, освобождения WAV, действий окна и порядка загрузки JavaScript.
- Проверены 163 автономных теста, 17 встроенных проверок исходников и 27 шагов WebView2 с тестовым вводом. Сформированный документ и 14 пар снимков интерфейса совпали с исходными.

## 2026-12-25 — ZeTer VoiceFlow · Единый бренд и публикация

**Причина и результат:** Название ZeTer VoiceFlow и материалы о продукте согласованы; сведения о конкретном готовом файле следует проверять в Releases.

- Обновлены название, ссылки, галерея из семи скриншотов и стабильная Windows-сборка.

## 2026-12-25T21:39:39+03:00 — ZeTer VoiceFlow · Диктовка по паузам, GigaAM и совместимость CUDA

**Причина и результат:** Пользователь получил дополнительные локальные модели и более устойчивый выбор устройства распознавания. При несовместимом режиме CUDA предусмотрен переход на другой режим либо CPU.

- Добавлены GigaAM v4 для русского и английского и v3 для русского. Локальные модели E2E RNN-T работают на CPU через ONNX Runtime. В каталоге можно установить и проверить файлы, отменить загрузку, измерить скорость или вернуться к одной из шести моделей Whisper. Личные настройки Whisper сохраняются.
- Исправлена проверка CUDA для Whisper. При неверном распознавании контрольной записи программа проверяет другой режим вычислений на видеокарте и при необходимости переходит на процессор.
- Исправлены выбор микрофона после изменения числа каналов, проверка частоты, обнаружение потери устройства и обработка сочетаний клавиш. Появились пояснения к настройкам и предупреждения об ограничениях ввода.
- При диктовке по паузам программа реже разрезает слова, освобождает обработанный звук и отделяет речь до смены поля от новой. Запоздалые фразы доступны для восстановления. Добавлена печать без буфера для коротких строк. Команды переноса распознаются и без точки перед ними.
- Обновлены исходники Python, интерфейс WebView2, зависимости и сборка EXE. В [галерее](docs/Screenshots) семь снимков программы с демонстрационными данными. [Как выбрать модель и настроить ввод](RELEASE_NOTES_RU.md).

## 2026-12-25T16:11:35+03:00 — ZeTer VoiceFlow · Диктовка в выбранное окно и интерфейс WebView2

**Причина и результат:** Расширен полный сценарий от выбора микрофона и горячей клавиши до вставки, редактирования и экспорта. Неотправленная фраза не должна исчезнуть.

- Первичная настройка, выбор микрофона, уровня сигнала и языка в главном окне. Добавлены светлая и тёмная темы, компактная панель с таймером, индикатором звука и целью ввода.
- Два нажатия или удержание сочетания клавиш, готовая фраза либо вставка по паузам. Исправлены пропуск последних слов, склейка дословных фрагментов, повторная обработка событий и отправка после смены окна к моменту остановки. Неотправленные фразы доступны для ручной вставки.
- Редактор с исходником, сравнением правок, поиском, заменой и экспортом TXT. Семь стилей, профили приложений, словарь, шаблоны, списки, исправление времени, защищённые голосовые команды и необязательная обработка через локальную Ollama.
- Каталог из шести моделей Whisper, проверка локальных файлов, явная установка с отменой и замер скорости. Проверка CUDA учитывает распознанные слова. При сбое в авторежиме используется процессор.
- Настройки сохраняются с резервной копией. История выключена при первом запуске. Звук диктовки обрабатывается в памяти. Новые журналы исключают содержание диктовки.
- Проверены 131 тест, 16 встроенных проверок Windows-сборки и три синтетические русские фразы в двух режимах языка. Проверка WebView2 выполнена на исходниках. Реальный микрофон, физические горячие клавиши и ввод в сторонние приложения требуют отдельной проверки.

## 2026-09-25 — модульная архитектура и AI-навигация

**Причина и результат:** Старый единый файл разделён на компоненты без намеренного изменения поведения; это упростило точечные исправления и проверку.

- Монолитный voiceflow.py разделён на пакет voiceflow_app: runtime, services, ui и app boundaries.
- VoiceFlowOfflineApp разделён на UI/controls/hotkeys/recording/streaming/actions mixins без намеренного изменения пользовательского поведения.
- voiceflow.py оставлен тонким совместимым entrypoint для команды запуска и PyInstaller.
- Сохранён source/frozen contract расположения voiceflow_logs и voiceflow_settings.
- CI теперь компилирует весь package и проверяет structural repository contracts.
- Добавлены AGENTS.md, AI_CONTEXT, DEVELOPMENT и обновлённая архитектурная карта.
- Для проходки запускается обновление Windows portable binary и packaged self-test.

## 2026-09-25 — Архитектура 2.0: проверяемое ядро диктовки

**Причина и результат:** Логику повторов текста, пунктуации и голосовых команд отделили от оконного интерфейса для проверки без микрофона и GUI.

- Realtime dedupe/punctuation/final-tail/voice-command decisions вынесены в независимый voiceflow_app/core/realtime.py.
- Recording state classification вынесена в core/recording_state.py.
- Windows hotkey edge/debounce state machine вынесена в core/hotkey_state.py и подключена к polling/handler runtime.
- Добавлены независимые regression tests без Tkinter, микрофона и Whisper.
- app/main_window.py, app/recording.py и app/hotkeys.py больше не используют wildcard context import.
- Добавлены architecture guards, запрещающие core импортировать runtime/context/Tkinter и возвращать wildcard в новые state owners.
- Пользовательская образовательная документация перенесена из корня docs/ в docs/user-guide/.
- Техническая документация и AI-навигация обновлены под новые boundaries.
- Windows portable binary пересобирается и проходит packaged self-test.

### Исправление проверки

- Удалён оставшийся фрагмент старой inline hotkey edge-логики, который попал в mechanical extraction и вызвал IndentationError в первом CI run Architecture 2.0.
- Runtime polling теперь имеет один source of truth: core/hotkey_state.py.

## 2026-09-25 — Архитектура 2.1: разделение среды выполнения

**Причина и результат:** Убраны неявные импорты и разделены владельцы настроек, диагностики и Windows-интеграции.

- Удалён transitional voiceflow_app/context.py.
- ui.py, controls.py, streaming.py, actions.py и entrypoint.py переведены с wildcard context imports на явные owner imports.
- 1400+ строк runtime.py разделены на config.py, diagnostics.py, dependencies.py, hotkey_config.py, settings.py, voice_commands.py и windows.py.
- runtime.py оставлен только как небольшой backward-compatible facade для ещё не мигрированных legacy services/UI и внешних import paths.
- Добавлены architecture guards: context.py не может вернуться незаметно, app orchestration не допускает wildcard imports, runtime facade ограничен по размеру.
- AI/architecture документация синхронизирована с новыми владельцами.
- Windows portable binary пересобирается после изменения import/package graph.

### Уточнение теста архитектуры 2.1

- Обновлён repository contract для APP_DIR: после декомпозиции canonical owner пути приложения находится в config.py, а не в compatibility runtime.py.
- Первый Architecture 2.1 CI run подтвердил compile и остальные 27 тестов; stale structural oracle исправлен без изменения runtime behavior.

### Усиление самопроверки EXE

- voiceflow.py дополнительно упрощён: теперь он импортирует только startup entrypoint.
- GUI/app import graph перенесён за --self-test gate; packaged self-test ловит import regressions и пишет structured JSON evidence.
- GitHub Actions smoke-test получил bounded 90-second timeout, принудительное завершение зависшего EXE и вывод self-test payload.
- Это устраняет возможность бесконечно ждать windowed PyInstaller error dialog при import-time regression.

### Проверка совместимости фасада

- Packaged self-test локализовал ImportError: runtime facade не реэкспортировал HOTKEY_START_GUARD_SECONDS.
- Константа возвращена в compatibility surface.
- Добавлен AST contract, который проверяет, что все явные app imports из runtime действительно существуют в facade до запуска packaging.

## 2026-09-25 — Архитектура 2.2: устранение внутренних зависимостей от фасада

**Причина и результат:** Внутренние модули обращаются к непосредственным владельцам функций, что уменьшает связанность и вероятность ошибок импорта.

- Удалены все внутренние imports из voiceflow_app/runtime.py.
- services/audio.py, services/transcription.py, services/text_cleaner.py, ui/notifications.py и ui/tray.py переведены с wildcard runtime imports на явные canonical owners.
- app/main_window.py, app/recording.py и app/hotkeys.py также переведены с compatibility facade на config/diagnostics/dependencies/hotkey_config/settings/windows.
- Во всём voiceflow_app теперь запрещены wildcard imports.
- runtime.py сокращён до внешнего re-export-only compatibility facade без собственной implementation logic и внутренних consumers.
- Repository contracts механически запрещают возврат internal runtime dependencies и implementation внутрь facade.
- Windows package пересобирается для проверки нового import graph.

## 2026-09-25 — Архитектура 2.3: контракты сервисов и инверсия зависимостей

**Причина и результат:** Работа с устройствами, CUDA и вставкой текста получает явные границы: тесты могут моделировать отказ без реального оборудования.

- Audio-device enumeration вынесена из dependencies.py в отдельный audio_devices.py с injectable backend и offline fake-device tests.
- CUDA/DLL/subprocess probing вынесен из LocalTranscriber в cuda_runtime.py; transcriber получает backend_runtime и model_factory через явные injection seams.
- Windows registry startup и foreground/paste implementation разделены на windows_startup.py и windows_insertion.py; windows.py сохранён как совместимый re-export facade.
- Добавлены services/contracts.py с Protocol-контрактами для AudioRecorder, LocalTranscriber и LocalTextCleaner.
- Добавлены offline regression tests для microphone catalog, CUDA backend policy/preflight cache и соответствия concrete services объявленным contracts.
- Repository guards запрещают возвращать device discovery в dependencies.py и CUDA environment probing внутрь transcription service.
- Пользовательское runtime-поведение намеренно не менялось; Windows binary пересобирается для проверки нового dependency graph.

## 2026-09-25 — Архитектура 2.4: порты приложения и управление сессией без GUI

**Причина и результат:** Управление сессией записи и результатом вынесено из GUI; сохранён порядок остановки, важный для последнего фрагмента речи.

- Создан composition.py с injectable ApplicationServices; VoiceFlowOfflineApp больше не создаёт AudioRecorder/LocalTranscriber/LocalTextCleaner/NotificationManager/TrayManager напрямую.
- Concrete desktop services загружаются лениво в composition root, поэтому composition/session modules импортируются в offline tests без Tk/PortAudio/Whisper runtime.
- Создан app/session_controller.py: headless owner session_id, capture lifecycle, stable committed text и service pipeline frames -> WAV -> transcription -> optional cleanup.
- Realtime stable commits теперь записываются через session controller; streaming frames -> WAV -> Whisper orchestration также проходит через него.
- Recording start/stop/recovery делегируют recorder lifecycle session controller вместо прямого управления AudioRecorder из Tk mixin.
- Добавлены headless tests start -> frames -> transcription -> commit -> stop, double-start race, stop/restart, failed-start recovery, stop failure и finalizing race.
- Исправлен latent Architecture 2.3 regression: recording warm-up больше не вызывает удалённый private _windows_missing_cuda_dlls; добавлен public backend_candidates contract.
- Packaged self-test теперь строит default ApplicationServices и проверяет composition graph без открытия GUI.

### Сохранение порядка остановки в архитектуре 2.4

- Session controller теперь умеет раздельно stop capture и discard buffered frames.
- RecordingMixin сохраняет прежний realtime порядок: stop microphone -> signal streaming worker -> discard frames, чтобы не увеличивать риск потери последнего доступного chunk при stop race.
- Добавлен regression test на deferred frame discard.

## 2026-09-25 — Архитектура 2.5: правила диктовки и очереди без GUI

**Причина и результат:** Правила обработки фрагмента и очереди стали отдельно тестируемыми, статистика сигнала не вычисляется повторно без необходимости.

- Realtime timing/profile selection and chunk commit/cancellation decisions extracted from app/streaming.py into pure core/realtime_policy.py.
- Audio signal statistics moved into services/audio_analysis.py; NumPy is imported lazily only for production frame analysis, while thresholds/stat summaries have dependency-free regression tests.
- app/streaming.py now evaluates audio statistics once per candidate chunk instead of recomputing the same metrics for probable-speech detection.
- Main-thread queue decode/stale-session/UI routing moved from streaming.py into app/worker_dispatch.py.
- Added typed worker_messages.py contract with explicit message kinds/payloads, legacy tuple coercion and pure stale-session/after-stop gates.
- Hotkey polling, tray callbacks and streaming workers now enqueue typed worker messages instead of ad-hoc tuple literals.
- Added regression tests for timing profiles, pause/max-duration triggers, quiet/bad chunk advancement, final-chunk cancellation, noisy-room pause statistics and stale session filtering.
- Repository contracts now bound both streaming.py and worker_dispatch.py and prevent direct tuple queue producers from returning in critical producers.

## 2026-09-25 — Архитектура 2.6: фоновая обработка записи без GUI

**Причина и результат:** Фоновая обработка аудио отделена от интерфейса: временные WAV, контекст и результаты можно проверять независимо.

- Frame cursor, realtime transcription context, chunk processing, temporary WAV cleanup and typed result/warning production moved from app/streaming.py into app/realtime_worker.py.
- RealtimeWorkerEngine is GUI-free and accepts recorder/session/message ports plus injected audio-stat, cleanup, dedupe and sleep seams for deterministic offline tests.
- app/streaming.py is reduced to application-side setup plus a small engine adapter while retaining text-shaping/insertion helpers.
- Added headless integration regressions for speech→pause→result, noise→skip→continue, filtered-chunk cursor advancement, cancellation, context reset and transcription-failure recovery.
- Fixed a latent failure-masking path: transcription exceptions that occur before a WAV path is returned can no longer be replaced by an uninitialized wav_path cleanup error.
- Worker queue typing in VoiceFlowOfflineApp now reflects typed/legacy-coercible message objects rather than tuple-only payloads.

## 2026-09-25 — Архитектура 2.7: подготовка текста и решения о вставке

**Причина и результат:** Решение о тексте и голосовых командах принимается до фактической вставки в Windows, чтобы проверять правила без побочных эффектов.

- Added app/realtime_text_pipeline.py as the headless owner of realtime cleanup, command splitting, inserted-text dedupe, punctuation-at-commit and final-tail decisions.
- app/streaming.py no longer wraps core realtime text decisions; it keeps Tk text rendering, actual paste/notification side effects and voice-control execution.
- worker_dispatch now builds a RealtimeResultPlan before any UI/paste effect and carries typed insertion/command decisions forward.
- Fixed a real metadata propagation bug: StreamResultPayload.commit_meta (sentence pause, forced commit, Whisper sentence end) is now passed into the insertion planner instead of being dropped before punctuation-at-paste.
- Exact paste payload (including trailing separator), raw-vs-cleaned selection and command-vs-text separation are regression-tested without Tk or Windows APIs.
- Worker engine now receives cleanup/dedupe callbacks directly from RealtimeTextPipeline, keeping one text-policy owner across recognition and insertion stages.

## 2026-09-25 — Архитектура 2.8: безопасная передача текста в другие программы

**Причина и результат:** Буфер обмена, выбор целевого окна и выполнение команд отделены от логики аудио; это снижает риск скрытой зависимости тестов от Windows.

- Added stdlib-only TextInsertionPort / VoiceActionPort plus structured DeliveryResult.
- Added desktop_delivery.py as the concrete clipboard/current-target/pyautogui adapter boundary with injectable seams for offline tests.
- Added headless app/realtime_delivery.py controller; realtime insertion and voice-command execution now flow through injected ports instead of importing desktop APIs in streaming.py.
- ApplicationServices now composes delivery ports alongside recorder/transcriber/cleaner/notification/tray services.
- Successful paste remains the only point after which HeadlessSessionController records committed text; failed delivery returns no committed text.
- Removed dead pre-realtime final-result pipeline: unused _process_audio_worker, RESULT/ERROR queue kinds/dispatch branches and unused asynchronous stream-finish queue finalizer.
- app/streaming.py no longer imports pyautogui, Windows target helpers or worker-message producers for legacy finalization.
- Added fake-backed tests for exact paste forwarding, failed-paste commit safety, voice-command reset metadata, whitespace voice payloads, clipboard fallback retention and key/hotkey/sequence delivery.

### Исправление синтаксиса архитектуры 2.8

- Removed a duplicated stream_warning branch header left by mechanical dead-branch extraction; the first 2.8 CI run stopped at compile with IndentationError before tests or packaging.
- No runtime behavior change beyond restoring valid worker-dispatch syntax.

### Исправление границ зависимостей архитектуры 2.8

- desktop_delivery.py no longer imports the shared dependencies.py facade, because that facade eagerly requires NumPy/sounddevice.
- pyperclip and pyautogui are imported as local optional desktop dependencies, so delivery adapter tests remain runnable before packaging dependencies are installed.
- Added a repository guard preventing desktop delivery from regaining the audio-runtime dependency.

### Отложенная загрузка адаптера Windows в архитектуре 2.8

- desktop_delivery.py no longer imports windows_insertion.py at module import time; default target capture and native Ctrl+V sender are resolved lazily only when actual delivery occurs.
- This prevents offline delivery tests and composition imports from transitively initializing the legacy audio dependency facade through windows_insertion.
- Desktop delivery tests now use structural fake targets and remain completely independent from Windows/audio modules.

### Исправление структурной проверки архитектуры 2.8

- Replaced the overly broad string guard for windows_insertion with an AST top-level import check.
- Function-local lazy Windows imports are now explicitly allowed while eager desktop/audio coupling remains forbidden.
- The previous run had all runtime delivery tests passing; only this structural oracle was incorrect.

## 2026-09-25 — Аудит журналов: запуск и «Логи проблем»

**Причина и результат:** Журналы позволили выявить задержку до блокировки второго экземпляра; блокировка теперь относится к раннему этапу запуска.

- Проанализирован пользовательский архив runtime-логов: crash/error/warning/traceback не обнаружены; CUDA runtime, large-v3 warm-up, hotkey polling, tray и shutdown завершились штатно.
- Выявлена startup-аномалия: первый log write происходил примерно за 8.5 секунды до single-instance lock из-за eager runtime imports.
- Single-instance mutex вынесен в lightweight single_instance.py и теперь берётся до diagnostics, third-party dependencies, Tk и application graph.
- diagnostics.py больше не создаёт/очищает логи и не пишет snapshot на import-time; logging запускается явно только после успешного single-instance gate.
- Это не позволяет случайному второму запуску очистить _last_run работающего экземпляра.
- Canonical папка runtime-диагностики переименована с voiceflow_logs в «Логи проблем».
- Старый voiceflow_logs не удаляется автоматически и остаётся в .gitignore для защиты старых приватных логов.
- Packaged self-test теперь дополнительно проверяет имя папки «Логи проблем» и полный ApplicationServices graph.
- Добавлены startup bootstrap regression tests без third-party/audio imports.

## 2026-09-24 — Автономный Windows EXE

Сборка включает Windows-бинарник и проверяемую поставку LanguageTool; для упакованной программы добавлялась самопроверка. Это сведения из коммитов [41d0fe5d](https://github.com/zeter1/ZeTer-VoiceFlow/commit/41d0fe5d), [72286715](https://github.com/zeter1/ZeTer-VoiceFlow/commit/72286715) и [0842aa33](https://github.com/zeter1/ZeTer-VoiceFlow/commit/0842aa33), а не новое подтверждение готового EXE.
