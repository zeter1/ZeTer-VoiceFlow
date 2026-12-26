# ZeTer VoiceFlow — Realtime Text Commit & Exact Insertion Plan

Read this before changing realtime cleanup, duplicate suppression, punctuation, raw-vs-cleaned insertion or trailing voice commands.

## Why this boundary exists

Recognition output is not yet the text that should be pasted.

Between Whisper and Windows insertion ZeTer VoiceFlow must decide:
- whether the text is usable;
- how LocalTextCleaner should process it;
- whether an open/ellipsis chunk must lose temporary punctuation;
- whether a repeated prefix has already been inserted;
- whether a trailing phrase is a voice command rather than dictated text;
- raw vs cleaned insertion according to user setting;
- punctuation from real pause / Whisper sentence end / forced commit;
- continuation casing;
- the exact payload sent to the paste side effect.

Those are headless decisions. Tk, clipboard and Windows focus are side effects and must stay outside the planner.

## Owner: app/realtime_text_pipeline.py

`RealtimeTextPipeline` depends on:
- `TextCleanerContract`;
- pure algorithms from `core/realtime.py`;
- pure command parsing from `voice_commands.py`.

It imports no Tkinter, pyautogui or Windows insertion adapter.

### clean_for_commit()

Used by `RealtimeWorkerEngine` before it emits a stream result.

Contract:
1. normalize whitespace;
2. reject empty and punctuation-only chunks. In literal mode keep the original words,
   otherwise match known noise phrases against the entire fragment;
3. call TextCleaner with `deep_grammar=False` for nonliteral input;
4. reject unusable cleaned form or safely fall back to valid raw text;
5. remove temporary sentence-ending punctuation for ellipsis/open chunks.

When focus can follow other apps with a mix of literal and nonliteral profiles,
the worker prepares both raw and cleaned text. A fragment accepted only by
the literal filter carries `literal_only` in `commit_meta` and stays out of
recognition context. The planner checks the active profile before parsing
commands or inserting it. Late results without a safe target stay in recovery.
See the profile switch tests in `tests/test_dictation_flow.py`.

### dedupe_chunk()

Uses the established core overlap algorithm while preserving intentional repeated exact voice-command phrases.
Overlap comparison and cutting use the same word boundaries for hyphenated words, times and decimal numbers.

### plan_stream_result()

Main headless boundary after worker dispatch acceptance.

Inputs:
- raw / cleaned worker text;
- already successfully inserted text;
- origin;
- stream mode;
- raw-vs-cleaned user choice;
- full `commit_meta`.

Outputs `RealtimeResultPlan`:
- raw display text with any combined text suffix;
- cleaned display text with the same suffix;
- optional command;
- whether command execution is permitted in current mode/origin;
- optional `RealtimeInsertionPlan`.

### RealtimeInsertionPlan

Contains:
- `text`: logical text that counts as successfully committed after paste;
- `paste_text`: exact external payload, including any leading separator between successful insertions;
- `selected_source`: raw or cleaned;
- `punctuation`: complete `PasteChunkDecision` evidence.

The session controller must record `text`, not `paste_text`, and only after paste succeeds.
With a session profile, `fragment_for_append` uses the last successful insertion to
choose the separator for the next piece. This preserves a template verbatim and
avoids spaces before punctuation or after an explicit line break. A field change
resets this context. Calls without settings keep the legacy trailing space.

## commit_meta is behavioral input

Worker metadata includes fields such as:
- `pause_seconds`;
- `sentence_pause`;
- `forced_commit`;
- `whisper_sentence_end`;
- original raw text evidence.

This metadata changes punctuation and continuation behavior.

Architecture 2.7 fixed a real bug where `worker_dispatch.py` received `commit_meta` but called the old stream-text handler without it. The recognition layer therefore knew about a pause while the final paste decision could lose that fact.

Guard this path:

```text
StreamResultPayload.commit_meta
        ↓
WorkerDispatchMixin
        ↓
RealtimeTextPipeline.plan_stream_result(commit_meta=...)
        ↓
core.prepare_stream_chunk_for_paste()
        ↓
RealtimeInsertionPlan
```

## Voice-command separation

With a settings snapshot, core/writing.py parses speech before expanding aliases or snippets.
Commands require an eligible hotkey target and enabled commands. The compatibility path
without settings uses split_stream_voice_command. A text suffix can be folded into
one insertion. The requested mark replaces automatic punctuation at the end of
that fragment, including in the editor. In that case execute_command is false.
In «Общение» a pause cannot restore a period removed by the style.

## Applying the plan

WorkerDispatchMixin._accept_fragment appends display text to the editor and handles
recovery. It calls RealtimeDeliveryController for the planned insertion and any
separate command. Record committed_text only on success. See [delivery](DELIVERY_PORTS.md).

## Final-tail decision

`RealtimeTextPipeline.final_tail()` chooses raw or cleaned final text consistently with the user's insertion preference, then delegates suffix overlap detection to the pure core.

This helper does not schedule another paste. The worker drains remaining frames at stop.

## Offline regression matrix

`tests/test_realtime_text_pipeline.py` proves:
- whitespace cleanup and open ellipsis softening;
- bad raw rejection before cleaner;
- invalid cleaned fallback to valid raw;
- pause metadata produces the expected sentence punctuation;
- forced mid-sentence commit preserves continuation casing;
- raw vs cleaned choice is explicit;
- preview mode never plans a paste;
- trailing send command is removed from normal text and planned separately;
- inserted-text dedupe happens before punctuation;
- final-tail uses the selected text source.

`tests/test_repository_contract.py` additionally prevents decision wrappers from drifting back into `streaming.py` and requires `commit_meta` propagation in dispatch.

## What is still a runtime concern

Headless tests prove the planned text, not whether another application actually accepts it.

Still NOT VERIFIED without interactive Windows evidence:
- clipboard/native paste behavior in a specific target;
- foreground/focus races;
- privilege mismatch;
- pyautogui command execution;
- real Whisper punctuation quality and pause timing.

## Delivery port handoff

Architecture 2.8 moves the actual paste/action call behind `RealtimeDeliveryController`. `RealtimeTextPipeline` still owns **what** should happen; delivery ports own **performing** the external effect.

Read DELIVERY_PORTS.md when the planned text is correct but the desktop action is wrong.
