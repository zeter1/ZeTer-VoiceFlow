# Карта задач VoiceFlow

Ищи по симптому. Пути функций указаны от `voiceflow_app/`, имена проверок от `tests/`.
Для одной строки обычно достаточно первого метода и теста. Второй метод показывает соседнюю границу.
Запуск и полная проверка приведены в [DEVELOPMENT](DEVELOPMENT.md).

| Задача | С чего начать | Ближайшие проверки |
|---|---|---|
| Запуск, второй экземпляр, журналы | `entrypoint.py:main`, `diagnostics.py:configure_logging` | `test_startup_bootstrap.py`, `test_privacy.py` |
| Сборка приложения из сервисов | `composition.py:build_default_application_services`, `app/main_window.py:VoiceFlowOfflineApp` | `test_composition.py` |
| Выбор микрофона | `audio_devices.py:resolve_input_label`, `app/controls.py:ControlsMixin.refresh_microphones`, `app/recording.py:RecordingMixin._select_microphone` | `test_audio_devices.py`, `test_live_input.py`, `test_dictation_flow.py` |
| Захват звука, обрыв | `services/audio.py:AudioRecorder.start`, `app/recording.py:RecordingMixin.check_audio_health` | `test_session_controller.py` |
| Сочетания, удержание | `app/hotkeys.py:HotkeyMixin._handle_global_hotkey`, `app/streaming.py:StreamingMixin._start_worker` | `test_hotkey_state.py`, `test_live_input.py` |
| Старт, стоп, повторный запуск | `app/recording.py:RecordingMixin.stop_recording`, `app/session_controller.py:HeadlessSessionController.stop_capture` | `test_session_controller.py`, `test_recording_state.py`, `test_dictation_flow.py` |
| Шум, пауза, разрез слова | `services/audio_analysis.py:stream_audio_stats`, `core/realtime_policy.py:decide_chunk_commit` | `test_realtime_audio.py`, `test_realtime_policy.py` |
| Последние слова, повторы обработки | `app/realtime_worker.py:RealtimeWorkerEngine.process_frames`, `app/realtime_worker.py:RealtimeWorkerEngine.run` | `test_realtime_worker.py` |
| Поздний результат, очередь | `worker_messages.py:classify_stream_result`, `app/worker_dispatch.py:WorkerDispatchMixin._handle_worker_message` | `test_worker_messages.py` |
| Whisper, CUDA, переход на CPU | `services/transcription.py:LocalTranscriber._select_model`, `cuda_runtime.py:CudaRuntimeProbe` | `test_cuda_runtime.py`, `test_live_input.py` |
| GigaAM, проверка файлов, ONNX | `services/gigaam.py:bundle`, `services/gigaam.py:recognize` | `test_gigaam.py` |
| Установка и отмена загрузки | `app/model_manager.py:ModelManagerMixin.install_model`, `services/models.py:ModelInstall` | `test_model_catalogue.py` |
| Форматирование, стиль, словарь | `core/writing.py:render`, `services/text_cleaner.py:LocalTextCleaner.clean` | `test_writing.py` |
| Слова, словари | `services/text_processing/normalization.py:NormalizationRules`, `services/text_processing/dictionaries.py:CleanupDictionaries` | `test_writing.py` |
| Запятые, грамматика | `services/text_processing/punctuation.py:PunctuationRules`, `services/text_processing/grammar.py:GrammarRules`, `app/background_tasks.py:BackgroundTasksMixin.task_done` | `test_writing.py`, `test_dictation_flow.py` |
| Дубли, пунктуация, выбор текста | `app/realtime_text_pipeline.py:RealtimeTextPipeline.plan_stream_result`, `core/realtime.py:dedupe_stream_chunk`, `core/realtime.py:fragment_for_append` | `test_realtime_text_pipeline.py`, `test_realtime_core.py`, `test_dictation_flow.py` |
| Разбор и исполнение команд | `core/writing.py:parse_speech`, `app/realtime_delivery.py:RealtimeDeliveryController.execute_voice_command` | `test_voice_commands.py`, `test_realtime_delivery.py` |
| Смена окна или поля | `app/recording.py:RecordingMixin.update_target`, `focus_guard.py:Guard` | `test_live_input.py`, `test_voiceflow_delivery.py` |
| Отказ вставки, восстановление | `app/worker_dispatch.py:WorkerDispatchMixin._accept_fragment`, `desktop_delivery.py:CurrentTargetTextInsertionAdapter` | `test_desktop_delivery.py`, `test_focus_guard.py` |
| Подготовка модели, обработка, замер | `app/model_manager.py:ModelManagerMixin.prepare_model`, `app/background_tasks.py:BackgroundTasksMixin.start_task` | `test_controls.py` |
| Список записей | `app/history_actions.py:HistoryActionsMixin.send_history` | `test_controls.py` |
| Настройки и история | `settings.py:SettingsStore`, `history.py:History` | `test_settings_recovery.py`, `test_history.py` |
| Обмен окна с Python | `app/ui.py:UiMixin._dispatch`, `ui/webview_host.py:document` | `ui/check.py:run_check` |
| Редактор и запись | `ui/web/editor.js`, `ui/web/recording.js` | `test_web_assets.py`, `ui/check.py:run_check` |
| Словарь, команды, история | `ui/web/dictionary.js`, `ui/web/commands.js`, `ui/web/history.js` | `ui/check.py:run_check` |
| Настройки и каталог | `ui/web/settings.js`, `ui/web/fields.js`, `ui/web/models.js` | `ui/check.py:run_check` |
| Связь со страницей | `ui/web/bridge.js`, `ui/web/components.js` | `test_web_assets.py` |
| Страницы и оформление | `ui/web/app.js`, `ui/web/index.html`, `ui/web/style.css` | `ui/check.py:run_check` |

Перед изменением протокола открой [схему и профильные документы](ARCHITECTURE.md).
Для сборки см. [сценарий Windows](../.github/workflows/python-check.yml).
Проверка интерфейса через `--ui-check` требует Windows. Автономные тесты не проверяют физические устройства.
