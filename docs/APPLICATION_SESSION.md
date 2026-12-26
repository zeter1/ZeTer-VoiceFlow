# ZeTer VoiceFlow — Application Composition & Headless Session

Жизненный цикл захвата, обработки и подтверждённой вставки.

## Ownership

`composition.py` — default concrete-construction boundary.

`ApplicationServices` содержит:
- `AudioRecorderContract`;
- `TranscriberContract`;
- `TextCleanerContract`;
- notification factory;
- tray factory;
- `TextInsertionPort` and `VoiceActionPort`.

`VoiceFlowOfflineApp` — Tk shell. Он получает services через constructor injection и не должен снова создавать concrete recorder/transcriber/cleaner/notification/tray напрямую.

`HeadlessSessionController` — authoritative owner:
- session_id;
- phase `idle → starting → recording → finalizing → idle`;
- committed realtime text;
- inserted_any;
- recorder lifecycle/recovery;
- frames → WAV → transcription → optional cleanup coordination.

## What stays outside the controller

Tk button/status/timer variables, notification layout, tray menu, global hotkey polling, current Windows paste target, clipboard/native insertion and pure punctuation/dedupe policy.

Это специально: controller должен импортироваться и тестироваться без GUI, microphone, Whisper, CUDA и Windows desktop.

## Production start path

1. `RecordingMixin.toggle_recording` checks the model and identifies the destination.
2. The application validates the microphone and takes a settings snapshot.
3. `session_controller.start_capture()` starts capture for a new session.
4. The worker starts with that session ID. The editor keeps the previous draft for recovery.

If start fails, `recover_idle()` restores the headless phase before the next attempt.

## Realtime fragment path

1. Streaming worker collects stable frames.
2. `session_controller.transcribe_frames(...)` coordinates recorder frames_to_wav and TranscriberContract.
3. The worker prepares a fragment. After queue acceptance the text pipeline plans display, insertion and commands.
4. Paste succeeds.
5. `session_controller.record_commit(text)` updates authoritative committed text.
6. Dedup/final-tail decisions read the controller-backed committed state.

## Stop-order invariant

Do not casually reorder:

`stop capture keeping frames → signal streaming stop-event → receive DRAINED for the same session → discard buffered frames → release Tk state`.

The explicit deferred-discard regression test exists because clearing frames before signalling the worker can create a stop race and lose the last available chunk.

## Headless tests

`tests/test_session_controller.py` exercises without Tk or hardware:
- start → frames → transcription → cleanup → stable commit → stop;
- duplicate/double start rejection;
- stop then restart and new session id;
- committed text reset on restart;
- failed start recovery;
- failed stop recovery;
- finalizing/restart race;
- deferred discard ordering.

`tests/test_composition.py` proves ApplicationServices can be built entirely from fakes.

`tests/test_repository_contract.py` ensures composition defaults stay lazy and recording uses the public transcriber backend contract.

## How to change lifecycle code

1. Identify whether the change is a pure decision, headless session transition, hardware service effect or Tk presentation.
2. Put it in the closest owner.
3. Add/adjust a headless regression test first when possible.
4. Preserve session id and stop-order invariants.
5. Run compile + full offline unittest suite.
6. For package-affecting changes run PyInstaller + packaged `--self-test`.
7. Real microphone/hotkey/CUDA/paste claims remain NOT VERIFIED until interactive Windows evidence exists.

## Связанные контракты

После успешной остановки захват уже может быть в IDLE, пока окно ждёт завершения
распознавания. Если остановка с сохранением кадров завершилась ошибкой, контроллер
остаётся в FINALIZING. Окно сообщает о сбое и передаёт сигнал остановки работнику.
До конца сессии остаток речи, включая слова команд, сохраняется в черновике
без автоматической вставки. Только DRAINED текущей сессии разрешает очистить буфер,
завершить запись в историю и начать следующую диктовку. Проверка повторного
запуска и запоздалого результата находится в `tests/test_dictation_flow.py`.

- [Курсор кадров и очередь](REALTIME_PIPELINE.md)
- [Выбор текста](REALTIME_TEXT_COMMIT.md)
- [Подтверждение после успешной вставки](DELIVERY_PORTS.md)
