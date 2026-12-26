# ZeTer VoiceFlow — Realtime Pipeline, Worker Engine & Queue Contracts

Для изменений пауз, границ фрагмента, очереди и завершения распознавания.

## Pipeline

```text
app/streaming.py
  builds RealtimeWorkerConfig + starts thread
                ↓
        RealtimeWorkerEngine
          ↙             ↘
services/audio_analysis  core/realtime_policy
          \             /
           audio facts + wait/advance/commit
                ↓
      AudioRecorder frame cursor
                ↓
 HeadlessSessionController.transcribe_frames()
                ↓
     in-memory WAV → LocalTranscriber → Whisper / GigaAM
                ↓
 cleanup/dedupe + raw/clean worker context
                ↓
        typed WorkerMessage
                ↓
       app/worker_dispatch.py
                ↓
 stale/after-stop gate + main-thread application
                ↓
       UI / Windows insertion
```

Authoritative recording `session_id` and committed **inserted** text remain owned by `HeadlessSessionController`. The worker engine owns only its per-worker frame cursor and transcription prompt contexts.

## Owner: services/audio_analysis.py

Input: captured frame arrays + sample rate.

Output facts:
- duration;
- RMS / peak / peak-to-RMS;
- active sample ratio;
- raw trailing silence;
- adaptive speech trailing silence;
- combined pause seconds;
- estimated noise and speech thresholds.

Noisy-room logic uses short RMS windows so constant fan/PC noise is less likely to erase real pauses.

Import-time contract: NumPy is lazy. Pure policy/engine tests can import without initializing PortAudio/audio runtime.

## Owner: core/realtime_policy.py

Input: audio facts + realtime profile.

Output: `ChunkCommitDecision`.

Cursor meaning of the decision:
- below minimum duration → `commit=False, advance_frame=False`: keep accumulating;
- enough duration but not probable speech → advance past noise;
- pause detected → commit;
- max duration reached → forced commit;
- final short/quiet chunk → skip/advance;
- stop with `STREAM_FINAL_CHUNK_ON_STOP=False` → skip final inference.

Timing thresholds must not be copied into streaming or worker-dispatch modules.

## Owner: app/realtime_worker.py

`RealtimeWorkerEngine` is the headless background-loop owner.

Responsibilities:
- keep `last_frame_index`;
- read new recorder frames;
- evaluate the commit policy once and recalculate audio statistics if a forced cut shortens the chunk;
- build `SessionTranscriptionRequest`;
- call the session transcription port;
- keep raw/clean transcription prompt context;
- filter bad/empty chunks through injected cleanup;
- dedupe through injected text policy;
- exclude trailing voice commands from prompt context;
- build commit metadata;
- publish `StreamResultPayload` / `StreamWarningPayload`;
- close in-memory WAV streams or release temporary paths;
- handle worker cancellation/final-chunk policy.

The engine imports no Tkinter and no Windows insertion/UI adapter.

### Frame cursor contract

`AudioRecorder` keeps absolute frame indices while releasing consumed PCM. A detected input change records a cut. The worker finishes the previous span, resets recognition context and includes `first_frame` in the next result. The dispatcher compares it with `target_since_frame` before delivery. A result from before the change cannot execute actions or write to the newly selected field.


This is a critical regression boundary.

```text
too short during capture      → KEEP cursor
too short or quiet at stop    → ADVANCE cursor
noise / not probable speech   → ADVANCE cursor
filtered hallucination/empty  → ADVANCE cursor
valid or deduped transcription→ ADVANCE cursor
transcription exception       → KEEP cursor, emit warning, retry overlap
```

The old filtered-chunk bug came from retaining a bad/growing chunk indefinitely. Do not reintroduce retry retention for known filtered/noise text without a new explicit bounded design and regression proof.

### Error and WAV cleanup contract

Production uses an in-memory WAV. If transcription raises, the session controller closes the buffer.
After a transcript returns, the worker calls `_release_wav` in finally, including on cleanup or queue errors.
File-backed adapters return a temporary path instead.

`process_frames` calls `_select_chunk` to decide which audio to transcribe. The engine
passes the transcript to `_process_transcript`, then advances the cursor. For new
text, `_text_delta` and `_update_context` handle overlap and prompts. `_build_payload`
preserves the original start, selected end, pause data and sentence flags.

Why: `transcribe_frames()` can throw before returning a transcript. Cleanup must preserve that original exception so logs and `StreamWarningPayload.error` report the real failure, not an `UnboundLocalError` from cleanup.

### Context reset

Voice commands can request message-context reset through `stream_context_reset_event`. On reset the worker clears raw and cleaned prompt contexts before the next transcription request. Recording session id does not change.

## Owner: app/streaming.py

The adapter selects preview or external delivery, builds the worker configuration,
passes cleanup and dedupe callbacks, and starts the thread. Whole phrases and held
hotkeys wait for stop. The thread sends DRAINED in finally. RecordingMixin signals stop.

## Owner: worker_messages.py

Background → main-thread schema:
- `WorkerMessageKind`;
- `WorkerMessage`;
- typed payload dataclasses;
- `put_worker_message()`;
- pure stale/after-stop session gates.

`coerce_worker_message()` accepts legacy two-item tuples only as a migration seam. New producers should remain typed.

## Owner: app/worker_dispatch.py

Main-thread consumer:
- decode worker message;
- reject stale session results;
- accept a matching result during finalization, reject it after finalization ends;
- update Tk/application state;
- route hotkey/tray/external actions;
- finish recording finalization;
- drain/poll queue.

It must not perform audio analysis or Whisper inference.

## Race contracts

### Old worker after restart

Session-7 worker may finish physically after session 8 starts. Its message must be rejected by current-session gate.

### Immediate stop

A current-session realtime result arriving after recorder stop is ignored unless the app is in explicit finalization.

### Stop ordering

Keep:
`stop capture keeping frames → signal worker → accept final results → DRAINED → discard buffered frames`.

### Cancellation responsiveness

Production uses `STREAM_FINAL_CHUNK_ON_STOP=True`. The current worker processes only frames after its cursor. Hold and whole-phrase sessions wait for the stop signal before starting inference. Live dictation leaves the cursor at the first unprocessed frame. The matching DRAINED message completes finalization on the UI thread. A target lost at stop stays unavailable until the next session.

See `tests/test_realtime_worker.py` for the two-batch cursor test and `tests/test_voiceflow_delivery.py` for focus changes at stop.

## Offline proof

- `tests/test_realtime_audio.py` — signal facts/noisy-room pause;
- `tests/test_realtime_policy.py` — timing and wait/advance/commit/cancel;
- `tests/test_realtime_worker.py` — speech→result, noise→continue, filtered recovery, transcription-error retry, stop cancellation and context reset;
- `tests/test_worker_messages.py` — typed queue and stale/after-stop gates;
- `tests/test_realtime_core.py` — dedupe/punctuation/final-tail;
- `tests/test_session_controller.py` — session lifecycle/recovery/stop ordering;
- `tests/test_repository_contract.py` — module size/headless/import ownership guards.

## Runtime evidence still required

Automated tests and packaged self-test do **not** prove:
- real microphone/noise thresholds;
- real Whisper latency/accuracy;
- CUDA behavior on a specific GPU;
- hotkey timing under desktop load;
- tray callbacks;
- insertion into Chrome/Firefox/Telegram/elevated or unusual Windows applications.

Mark those claims `NOT VERIFIED` until interactive Windows evidence exists.

## After the queue

The main thread passes the full commit_meta into the [text planner](REALTIME_TEXT_COMMIT.md).
See [delivery](DELIVERY_PORTS.md) for Windows effects and commit on success.
