<p align="center">
  <img src="docs/voiceflow-banner.svg" alt="ZeTer VoiceFlow — local speech to text" width="100%">
</p>

<h1 align="center">ZeTer VoiceFlow</h1>
<p align="center"><strong>Your voice. Your text. Your computer.</strong><br>
Local voice typing and intelligent text processing for Windows.</p>

<p align="center">
  <a href="README.md">Русский</a> · <strong>English</strong>
</p>

<p align="center">
  <a href="https://github.com/zeter1/ZeTer-VoiceFlow/releases"><img src="https://img.shields.io/badge/Download%20for%20Windows-2563eb?style=for-the-badge&logo=windows&logoColor=white" alt="Download for Windows"></a>
  <a href="https://dkoles.com/"><img src="https://img.shields.io/badge/Developer%20website-334155?style=for-the-badge&logo=googlechrome&logoColor=white" alt="Developer website"></a>
</p>

<p align="center">
  <a href="https://github.com/zeter1/ZeTer-VoiceFlow/releases"><img alt="Release" src="https://img.shields.io/github/v/release/zeter1/ZeTer-VoiceFlow?style=flat-square&color=2563eb"></a>
  <a href="https://github.com/zeter1/ZeTer-VoiceFlow/releases"><img alt="Downloads" src="https://img.shields.io/github/downloads/zeter1/ZeTer-VoiceFlow/total?style=flat-square&color=0891b2"></a>
  <a href="https://github.com/zeter1/ZeTer-VoiceFlow/actions"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/zeter1/ZeTer-VoiceFlow/python-check.yml?branch=main&style=flat-square"></a>
  <a href="https://github.com/zeter1/ZeTer-VoiceFlow/commits/main"><img alt="Last commit" src="https://img.shields.io/github/last-commit/zeter1/ZeTer-VoiceFlow/main?style=flat-square&color=64748b"></a>
  <a href="https://github.com/zeter1/ZeTer-VoiceFlow"><img alt="Repository size" src="https://img.shields.io/github/repo-size/zeter1/ZeTer-VoiceFlow?style=flat-square"></a>
  <a href="https://github.com/zeter1/ZeTer-VoiceFlow/stargazers"><img alt="Stars" src="https://img.shields.io/github/stars/zeter1/ZeTer-VoiceFlow?style=flat-square"></a>
  <img alt="Windows x64" src="https://img.shields.io/badge/Windows-x64-0078D4?style=flat-square&logo=windows">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.11--3.13-3776AB?style=flat-square&logo=python&logoColor=white">
  <img alt="Offline" src="https://img.shields.io/badge/Recognition-Offline-15803d?style=flat-square">
</p>

---

## About

**ZeTer VoiceFlow** is an intelligent voice typing system for Windows. It combines local speech recognition, text processing, voice editing and insertion into the active application. Dictate AI-agent tasks, messages, documents and scripts, or prepare drafts in its built-in editor.

After model installation, core recognition works without internet access, a cloud account or an OpenAI API key. Ordinary dictation does not require Ollama or a separate language model.

| **8 speech models** | **7 writing styles** | **CPU / NVIDIA CUDA** |
| :---: | :---: | :---: |
| Whisper and GigaAM | From verbatim to AI prompts | CUDA for Whisper |
| **3 target-change policies** | **Voice commands** | **Local history** |
| Pause, follow, draft | Punctuation and keyboard actions | Opt-in, off by default |

## Contents

[Download](#download) · [First launch](#first-launch) · [Features](#features) · [How it works](#how-it-works) · [Use cases](#use-cases) · [Seven writing styles](#seven-writing-styles) · [Recognition models](#recognition-models)

[Operating modes](#operating-modes) · [Dictionary and voice templates](#dictionary-and-voice-templates) · [Built-in editor](#built-in-editor) · [Local AI and grammar](#local-ai-and-grammar) · [Interface](#interface) · [System requirements](#system-requirements) · [Privacy](#privacy)

[Performance](#performance) · [Architecture and quality](#architecture-and-quality) · [FAQ](#faq) · [Development](#development) · [Documentation and support](#documentation-and-support) · [Author and license](#author-and-license)

## Download

<p align="center"><a href="https://github.com/zeter1/ZeTer-VoiceFlow/releases"><img src="https://img.shields.io/badge/Download%20ZeTer%20VoiceFlow-Windows%20x64-2563eb?style=for-the-badge&logo=windows&logoColor=white" alt="Download ZeTer VoiceFlow"></a></p>

| Item | Details |
|---|---|
| Platform | Windows x64 |
| Format | Portable ZIP |
| Archive | `ZeTer-VoiceFlow-Windows-x64.zip` |
| Executable | `ZeTer VoiceFlow.exe` |
| Integrity | SHA-256 published alongside the archive |
| Versions | [All stable and previous releases](https://github.com/zeter1/ZeTer-VoiceFlow/releases) |

Open the [Releases page](https://github.com/zeter1/ZeTer-VoiceFlow/releases), select the current stable release and download the ZIP under Assets. Extract the entire archive: keep the EXE beside the `_internal` folder. No separate Python installation is needed. The main window requires Microsoft Edge WebView2 Runtime; recognition models are installed separately.

## First launch

1. Download the ZIP from [Releases](https://github.com/zeter1/ZeTer-VoiceFlow/releases) and extract it completely.
2. Start `ZeTer VoiceFlow.exe`.
3. Choose a microphone in settings and check its input level.
4. Open recognition models, install a suitable model, wait for validation and select it.
5. Start with toggle recording and pause-based insertion. Place the cursor in the desired field.
6. Press **Ctrl + Shift + Space** (default for fresh settings), speak a phrase, pause briefly and continue.
7. Press the shortcut again to stop. The main-window record button creates a draft.

## Features

| Feature | Benefit |
|---|---|
| 🎙️ Voice typing | Dictate into the active field or create a draft |
| 🧠 Two engines, eight models | Six Whisper models and two GigaAM models, with local installation and validation |
| ⚡ CPU and NVIDIA CUDA | Run without a discrete GPU or accelerate Whisper on compatible NVIDIA hardware |
| ⌨️ Global shortcuts | Configurable toggle and hold-to-record modes |
| 📝 Editor | Seven writing styles, original/edit comparison, search, replacement and TXT export |
| 📚 Dictionary and templates | Custom replacements, voice templates and lists |
| 🎛️ Voice commands | Punctuation, editing and protected keyboard actions |
| ✨ Local Ollama | Optional additional text processing with a configured local model |
| 🪟 Windows integration | System tray, compact mode, autostart and application profiles |
| 🔒 Privacy | Local recognition; history disabled by default |
| 🛡️ Target control | Three target-change policies and checks before insertion |
| 📋 Formatting | Supported time corrections and numbered lists in draft/whole-phrase mode |
| 🧾 Grammar | Optional local LanguageTool checking with Java |
| 🕓 History | Search and reopen stored dictations when enabled |

## How it works

`Microphone → Whisper / GigaAM → text processing → target validation → editor or active Windows field`

Audio is captured and recognized locally. The app applies text preferences, dictionary replacements and commands, then prepares the result for insertion. In pause-based mode, stable fragments are delivered during speech; already delivered text should not be duplicated when recording stops.

## Use cases

| Scenario | Example |
|---|---|
| Development and vibe coding | Dictate tasks and prompts for ChatGPT, Codex and other tools |
| Document work | Emails, notes, reports and drafts |
| Content creation | Articles, scripts and posts |
| Everyday communication | Messages in browsers and messengers |

### Development and vibe coding

- Dictate tasks with Russian section labels for task, context, constraints and response format using the AI prompts style.
- Prepare bug reports, requirements, notes and prompts for ChatGPT, Codex, Claude or Cursor.
- Use Programming for filenames and supported spoken symbols, and the dictionary for library and API names.
- Assign styles by application executable name; review the text before sending.

These are ordinary dictation scenarios in compatible input fields, not direct API integrations or a guarantee of compatibility with every version of those applications.

## Seven writing styles

Choose a default style or assign different styles to individual applications. Core formatting rules run locally without generative AI.

| Style (Russian UI name) | Purpose | Example input → output |
|---|---|---|
| Clean text (Чистый текст) | Filler removal, repetitions, punctuation and formatting | `текст` → `Текст` |
| Conversation (Общение) | Casual messages | `Привет.` → `Привет` |
| Business (Деловой стиль) | Formal greetings and wording | `Привет, Иван` → `Здравствуйте! … Иван` |
| AI prompts (Для нейросетей) | Structure tasks, context and constraints | `Задача проверить данные` → `Задача: проверить данные` |
| Programming (Программирование) | Spoken symbols and filenames | `api точка py` → `api.py` |
| Script (Сценарий) | Scene, shot and narrator labels | `Кадр город` → `КАДР · город` |
| Verbatim (Дословно) | Original recognition without styling | `э, ну это...` → unchanged |

<details>
<summary><strong>Smart formatting examples: time corrections and lists</strong></summary>

**Time correction**

> Встречаемся завтра в пять, нет, в шесть вечера.

Result: **Встречаемся завтра в шесть вечера.** (Meet tomorrow at six, not five.)

**Sequential numbering**

> Пункт один купить хлеб пункт два забрать заказ

Result:

1. купить хлеб
2. забрать заказ

These transformations apply to drafts and whole-phrase delivery. Already inserted live text is not rewritten. Time correction is limited to supported patterns rather than arbitrary semantic mistakes.

</details>

Examples are based on the [formatting rules](voiceflow_app/core/writing.py) and [regression tests](tests/test_voiceflow_upgrade.py). Actual results depend on recognition, settings and context. Several formatting rules and the command vocabulary are Russian-specific; these examples do not imply equivalent behavior in every recognition language.

## Recognition models

| Engine | Languages | Device | When to try |
|---|---|---|---|
| Whisper | Multilingual | CPU / NVIDIA CUDA | Multiple languages and a choice of model sizes |
| [GigaAM v3](https://huggingface.co/istupakov/gigaam-v3-onnx) | Russian | CPU, ONNX INT8 | Russian dictation; approximately 226 MB download |
| [GigaAM v4](https://huggingface.co/istupakov/gigaam-v4-onnx) | Russian and English | CPU, ONNX INT8 | CPU dictation; approximately 253 MB download |

**Whisper:** `tiny`, `base`, `small`, `medium`, `large-v3`, `large-v3-turbo`.

| Scenario | Suggested starting point |
|---|---|
| Lower-powered CPU | Whisper tiny/base; compare with GigaAM for Russian |
| Russian speech without NVIDIA | GigaAM v4, then v3 or Whisper small for comparison |
| Powerful CPU | Whisper small or GigaAM, based on the speed test |
| NVIDIA GPU | Whisper automatic mode; medium or large-v3 if memory permits |

The model catalogue supports installation, cancellation, local file validation and a speed test using a built-in audio sample. Faster, Balanced and Quality profiles apply to Whisper. Automatic mode can fall back to CPU if CUDA validation fails; try INT8 + FP32 if recognition returns empty or repeated text. Actual latency depends on hardware, model, pauses and target application. GigaAM models are developed by Sber and provided in ONNX format by istupakov; no GigaChat account is required.

### All eight models

| Model | Languages | Device | File-size reference |
|---|---|---|---:|
| Whisper tiny | Multilingual | CPU / CUDA | ≥ 70 MB |
| Whisper base | Multilingual | CPU / CUDA | ≥ 140 MB |
| Whisper small | Multilingual | CPU / CUDA | ≥ 470 MB |
| Whisper medium | Multilingual | CPU / CUDA | ≥ 1,500 MB |
| Whisper large-v3-turbo | Multilingual | CPU / CUDA | ≥ 1,450 MB |
| Whisper large-v3 | Multilingual | CPU / CUDA | ≥ 3,000 MB |
| GigaAM v3 | Russian | CPU / INT8 | ~226 MB |
| GigaAM v4 | Russian / English | CPU / INT8 | ~253 MB |

Whisper figures are **minimum model.bin validation thresholds from the code**, not complete download sizes or RAM/VRAM requirements. GigaAM figures are approximate download sizes. Whisper language choices in the UI: auto, Russian, English, Spanish, German and French. GigaAM language coverage is determined by the model.

[Model catalogue](voiceflow_app/services/models.py) · [GigaAM implementation](voiceflow_app/services/gigaam.py)

## Operating modes

| Setting | Behavior |
|---|---|
| Toggle / two presses | Press once to start and again to stop |
| Hold | Record until the keys are released, then deliver the result |
| Pause-based insertion | Insert stable fragments during speech |
| Complete phrase | Deliver the result after recording stops |
| Pause until return | Pause insertion when the target changes; default for fresh settings |
| Follow cursor | Subsequent phrases may go to the new field; switch after the previous phrase appears |
| Standard · Ctrl + V | Uses the Windows clipboard; the latest phrase may remain there |
| Type without clipboard | Alternative for short lines; compatibility depends on target app |
| Continue in draft | After the target changes, recording continues in the draft; start a new dictation for another external target |

If a phrase could not be inserted because of timing or a window change, recover it manually using the copy-phrase control.

### Voice commands

The implemented command vocabulary uses Russian spoken phrases. Speak the command separately or at a supported phrase boundary.

| Say in Russian | Action |
|---|---|
| «Новая строка» / «Новый абзац» | New line / paragraph |
| «Точка», «Запятая», «Вопросительный знак», «Восклицательный знак» | Punctuation |
| «Пробел» / «Табуляция» | Space / Tab |
| «Команда удали символ» / «Команда удали слово» | Backspace / Ctrl+Backspace |
| «Команда отмени» | Ctrl+Z |
| «Команда выдели все» | Ctrl+A |
| «Команда скопируй» / «Команда вставь» | Ctrl+C / Ctrl+V |
| «Команда сохрани» | Ctrl+S |
| «Команда в начало строки» / «Команда в конец строки» | Home / End |
| «Команда вверх», «Команда вниз», «Команда влево», «Команда вправо» | Arrow keys |
| «Команда удали строку» / «Команда очисти поле» | Delete line / clear field |
| «Команда отправь сообщение» | Enter — effect depends on target app |

Keyboard actions require the prefix «команда» by default. The Commands screen can preview recognition without actual key presses. Verify the target before deleting or sending. Text insertion and command execution are separate; a failed insertion blocks the trailing command. [Command vocabulary](voiceflow_app/voice_commands.py).

## Dictionary and voice templates

| Tool | Example configuration |
|---|---|
| Custom terms | ChatGPT, TypeScript, ZeTer VoiceFlow |
| Spoken spelling replacement | `войс флоу` → `VoiceFlow` |
| Voice template | `вставь портфолио` → `My work — https://dkoles.com/` |
| Per-app styles | `telegram.exe` → Conversation |
| Remember correction | Save a corrected spelling through the editor |

These replacements and templates are configured by the user. Multiline templates are supported; longest matches take priority, replacements are literal and single-pass, and they cannot trigger new keyboard commands. User replacements work with both speech-model families.

## Built-in editor

The editor is a workspace for reviewing dictation and preparing text before moving it to another application.

| Feature | Purpose |
|---|---|
| Ready text / Original / Changes | Compare the result with recognized speech |
| Process | Reapply the selected style to the original |
| Search and replace | Find and replace one or all matches |
| Undo / Redo | Manage draft edits |
| Remember correction | Save a custom replacement |
| Restore previous text | Restore prior text when available |
| Copy / Save TXT | Transfer or export the result |

The Record button in the main window creates a draft. Use the global shortcut to dictate directly into another application.

## Local AI and grammar

**Ollama is an optional manual preview.** Speech recognition and basic styles work without it.

1. Install [Ollama](https://ollama.com/) and obtain a suitable local text model.
2. Ensure its local service is running on `127.0.0.1:11434`.
3. Enable Ollama preview in ZeTer VoiceFlow and enter the exact installed model name, for example `qwen3:4b`.
4. Prepare a draft, click Local AI, and review the result before applying it.

VoiceFlow checks whether the model is installed and rejects detected remote models. Text is sent to the local service only on explicit request. The Ollama model is separate from the speech model.

**LanguageTool:** optional grammar checking is available through Process when enabled. Java is required, and the first use may download language files. Basic formatting works independently.

## Interface

Seven actual application screenshots with demonstration data, arranged in a single full-width column. Select an image to view its original.

### 1. Dictation

Main window: microphone, recording mode, recognition and draft creation.

<p align="center"><img src="docs/Screenshots/01-dictation.png" alt="Dictation" width="100%"></p>

### 2. Text editor

Original text and edits, writing styles, search, replacement and export.

<p align="center"><img src="docs/Screenshots/02-editor.png" alt="Text editor" width="100%"></p>

### 3. Recognition models

Whisper and GigaAM catalogue, model installation, validation and speed testing.

<p align="center"><img src="docs/Screenshots/03-models.png" alt="Recognition models" width="100%"></p>

### 4. Dictionary

Custom replacements for names, terminology and difficult words.

<p align="center"><img src="docs/Screenshots/04-dictionary.png" alt="Dictionary" width="100%"></p>

### 5. Voice commands

Control punctuation, line breaks and keyboard actions.

<p align="center"><img src="docs/Screenshots/05-commands.png" alt="Voice commands" width="100%"></p>

### 6. Compact mode

A compact panel with a timer, audio indicator and input target.

<p align="center"><img src="docs/Screenshots/06-compact.png" alt="Compact mode" width="100%"></p>

### 7. Settings

Microphone, shortcuts, recording modes and text delivery.

<p align="center"><img src="docs/Screenshots/07-settings.png" alt="Settings" width="100%"></p>

### Appearance settings

| Setting | Options |
|---|---|
| Theme | System, light, dark |
| Editor text size | 14–32 |
| Mini panel | Mini, compact, with last phrase |
| Panel opacity | 40–100% |
| Placement | Drag and pin above other windows |
| Windows startup | Wait in the tray for a shortcut, without automatic recording |

The wide mini panel displays the last recognized phrase, which may be visible to others.

## System requirements

| Component | Requirements |
|---|---|
| OS | Windows x64 compatible with WebView2 Runtime |
| Microphone | Working input device with Windows permission |
| Interface | Microsoft Edge WebView2 Runtime |
| Processor | CPU mode needs no NVIDIA GPU; speed depends on model |
| GPU | Optional; CUDA requires compatible NVIDIA hardware, driver and CUDA/cuDNN |
| Storage and internet | Space for archive, extracted files and models; internet for model installation |
| Python | Source execution only: x64 Python 3.11–3.13 |

No fixed minimum RAM/VRAM or guaranteed recognition speed is claimed: requirements depend on the selected model and hardware.

## Privacy

- Core recognition runs locally after model installation; no OpenAI API key is required.
- Dictation audio is processed in memory; history is disabled by default.
- Settings and operational logs stay on the computer. New logs exclude dictated text.
- Standard insertion may modify the Windows clipboard; use the alternative mode when appropriate.
- Review diagnostic files for private information before sharing. See [SECURITY.md](SECURITY.md).

### Where data is stored

| Data | Storage |
|---|---|
| Current dictation audio | In memory |
| Settings, dictionary and templates | `voiceflow_settings/settings.json` |
| Optional text history | `voiceflow_settings/history.sqlite3` |
| Diagnostics | `Логи проблем/_last_run/` and individual run directories |

History supports 24 hours, 7 days, 30 days or indefinite retention. Disabling history stops new records but does not automatically erase existing entries; delete them in History. The database has no separate encryption. Consider Windows clipboard history and sync; older logs may contain dictated text. Enabling LanguageTool may require initial downloads.

## Performance

The built-in Measure speed action times a repeat recognition of a prepared test recording. This helps compare models on one computer, but does not measure full speech-to-insertion latency.

Use identical audio, language, device, precision settings and VAD for comparisons. Record cold startup, warmed recognition time, insertion latency, RAM/VRAM and recognition errors separately.

**Comparable public benchmarks for all eight models have not yet been published.** Model size, speed presets and CI results do not guarantee performance on a specific PC.

## Architecture and quality

```mermaid
flowchart TD
    A["Microphone · Audio Service"] --> B["Session Controller"]
    B --> C["Realtime Worker"]
    C --> D["Whisper / CTranslate2"]
    C --> E["GigaAM / ONNX Runtime"]
    D --> F["Text Pipeline"]
    E --> F
    F --> G["Styles · dictionary · commands"]
    G --> H["Delivery / Focus Guard"]
    H --> I["Active Windows field"]
    G --> J["Built-in editor"]
    J -. "Manual preview" .-> K["Local Ollama"]
```

Simplified diagram. The core is separated from Windows adapters, and session management and worker messages have dedicated contracts. Target checks, fragment deduplication, final audio draining, settings recovery and single-instance protection are implemented.

**Verification:** Python compilation → offline regressions → PyInstaller for package builds → packaged self-test → Portable ZIP + SHA-256 → stable release. Documentation-only changes do not trigger builds. Automated checks do not replace testing real microphones, CUDA, physical shortcuts or third-party applications.

[Architecture](docs/ARCHITECTURE.md) · [Realtime pipeline](docs/REALTIME_PIPELINE.md) · [Tests](tests/) · [GitHub Actions](https://github.com/zeter1/ZeTer-VoiceFlow/actions)

## FAQ

<details>
<summary><strong>Does dictation need internet access?</strong></summary>

Recognition works locally after model installation. Internet access is needed to install models and obtain updates.

</details>
<details>
<summary><strong>Do I need an NVIDIA graphics card?</strong></summary>

No. Whisper and GigaAM support CPU execution; CUDA is optional acceleration for Whisper.

</details>
<details>
<summary><strong>Why did text not appear in another window?</strong></summary>

Check the target-change policy and field compatibility. A fresh configuration pauses insertion by default. Undelivered fragments can be copied manually.

</details>
<details>
<summary><strong>Why does the main window not open?</strong></summary>

Check that the archive was fully extracted, the _internal folder is beside the EXE, and WebView2 Runtime is installed.

</details>
<details>
<summary><strong>Where are settings and diagnostic logs?</strong></summary>

Settings: `voiceflow_settings/settings.json`. Logs: `Логи проблем/run_YYYY-MM-DD_HH-MM-SS_PID/`. Latest run: `Логи проблем/_last_run/`. The legacy voiceflow_logs folder is not automatically deleted.

</details>

<details>
<summary><strong>How do I verify the downloaded ZIP?</strong></summary>

Run in PowerShell:

```powershell
Get-FileHash .\ZeTer-VoiceFlow-Windows-x64.zip -Algorithm SHA256
```

Compare Hash with the SHA-256 file from the same [release](https://github.com/zeter1/ZeTer-VoiceFlow/releases). A match verifies consistency with the published checksum, not trust in the publisher.

</details>

<details>
<summary><strong>How do I disable text transformations?</strong></summary>

Select Verbatim or disable insertion of edited text for external dictation. Disable voice commands separately if needed.

</details>

<details>
<summary><strong>What if CUDA fails or recognition repeats text?</strong></summary>

Try Auto, INT8 + FP32 or CPU. Check the NVIDIA driver and required CUDA/cuDNN components, then run the built-in check. For Russian speech without CUDA, try GigaAM.

</details>

<details>
<summary><strong>How do I move settings to another computer?</strong></summary>

Close the app, back up `voiceflow_settings` and copy it to the new extracted copy. If history is enabled, this folder contains personal text; transfer only necessary data. You may need to select the microphone or install models again on the new PC.

</details>

## Development

**Stack:** Python, faster-whisper / CTranslate2, GigaAM / ONNX Runtime, WebView2, Windows API, PyInstaller and GitHub Actions.

<details>
<summary><strong>Run from source</strong></summary>

Install x64 Python 3.11–3.13 and WebView2 Runtime on Windows.

```powershell
git clone https://github.com/zeter1/ZeTer-VoiceFlow.git
cd ZeTer-VoiceFlow
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip setuptools wheel
py -m pip install -r requirements.txt
py voiceflow.py
```

CUDA requires a compatible NVIDIA environment. Models are installed through the application catalogue.

</details>
<details>
<summary><strong>Architecture and verification</strong></summary>

The thin `voiceflow.py` entrypoint delegates to a modular application: audio capture, headless session controller, realtime worker, typed queue, text processing and delivery ports. Windows adapters are isolated from the testable core. See [architecture](docs/ARCHITECTURE.md).

```powershell
python -m compileall -q voiceflow.py voiceflow_app tests
python -m unittest discover -s tests -v
```

CI checks compilation and offline regression contracts. Packaging runs PyInstaller and a packaged self-test. CI does not replace real Windows microphone, physical shortcut, tray, CUDA and third-party insertion tests.

</details>

## Documentation and support

- [Architecture](docs/ARCHITECTURE.md)
- [Development and verification](docs/DEVELOPMENT.md)
- [AI/Codex repository map](docs/AI_CONTEXT.md)
- [AI agent instructions](AGENTS.md)
- [Import boundaries](docs/IMPORT_BOUNDARIES.md)
- [Application session lifecycle](docs/APPLICATION_SESSION.md)
- [Service contracts](docs/SERVICE_CONTRACTS.md)
- [Realtime pipeline](docs/REALTIME_PIPELINE.md)
- [Realtime text commit](docs/REALTIME_TEXT_COMMIT.md)
- [Delivery ports](docs/DELIVERY_PORTS.md)
- [Security](SECURITY.md)
- [Support](SUPPORT.md)
- [Changelog](CHANGELOG.md)
- [Release notes (RU)](RELEASE_NOTES_RU.md)

Report problems and suggestions in [GitHub Issues](https://github.com/zeter1/ZeTer-VoiceFlow/issues).

## Author and license

**Dmitry Kolesnichenko · ZeTer**

### Contact and social media

**Get in touch**

- [Website and portfolio](https://dkoles.com/)
- [Email](mailto:zeter11@gmail.com)
- [Telegram](https://t.me/zeter1)
- [LinkedIn](https://www.linkedin.com/in/zeter/)
- [GitHub](https://github.com/zeter1)

**Social media**

- [Facebook](https://www.facebook.com/zeter1)
- [VK](https://vk.ru/zeter1)
- [Instagram](https://www.instagram.com/zeter1992/)
- [TenChat](https://tenchat.ru/zeter)
- [X](https://x.com/zeter1)
- [Threads](https://www.threads.com/@zeter1992)
- [OK](https://ok.ru/zeter1)
- [Telegram group](https://t.me/zeterchat)

### License

The project is not distributed under an open-source license. Source code is published for portfolio review, implementation study and code review. Third-party component licenses remain applicable.

<p align="center"><strong>ZeTer VoiceFlow — turn your voice into text.</strong></p>
