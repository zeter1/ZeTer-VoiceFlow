<p align="center">
  <img src="docs/voiceflow-banner.svg" alt="ZeTer VoiceFlow — local speech to text" width="100%">
</p>

<h1 align="center">ZeTer VoiceFlow</h1>
<p align="center"><strong>Speak. Dictate. Create.</strong><br>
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

**ZeTer VoiceFlow** turns speech into text directly on your computer. Dictate messages, documents, articles or prompts for AI agents without switching to a separate speech recognition service. Two local model families — Whisper and GigaAM — deliver text to supported Windows input fields or create drafts in the built-in editor.

After model installation, recognition does not require continuous internet access, a cloud account or an OpenAI API key.

## Contents

[Download](#download) · [Features](#features) · [Interface](#interface) · [Models](#recognition-models) · [First launch](#first-launch) · [Modes](#operating-modes) · [FAQ](#faq) · [Development](#development)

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

## How it works

`Microphone → Whisper / GigaAM → text processing → target validation → editor or active Windows field`

Audio is captured and recognized locally. The app applies text preferences, dictionary replacements and commands, then prepares the result for insertion. In pause-based mode, stable fragments are delivered during speech; already delivered text should not be duplicated when recording stops.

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

## Use cases

| Scenario | Example |
|---|---|
| Development and vibe coding | Dictate tasks and prompts for ChatGPT, Codex and other tools |
| Document work | Emails, notes, reports and drafts |
| Content creation | Articles, scripts and posts |
| Everyday communication | Messages in browsers and messengers |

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

## First launch

1. Download the ZIP from [Releases](https://github.com/zeter1/ZeTer-VoiceFlow/releases) and extract it completely.
2. Start `ZeTer VoiceFlow.exe`.
3. Choose a microphone in settings and check its input level.
4. Open recognition models, install a suitable model, wait for validation and select it.
5. Start with toggle recording and pause-based insertion. Place the cursor in the desired field.
6. Press **Ctrl + Shift + Space** (default for fresh settings), speak a phrase, pause briefly and continue.
7. Press the shortcut again to stop. The main-window record button creates a draft.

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

If a phrase could not be inserted because of timing or a window change, recover it manually using the copy-phrase control.

### Voice commands

Commands cover periods, commas, question and exclamation marks, new lines and paragraphs, space and Tab, Backspace, word deletion, undo, select all, copy, paste, save, cursor movement and clearing a line or field. Keyboard actions require the command prefix by default. Check the Commands screen for the actual supported spoken vocabulary.

### Editor and Ollama

Compare the original text with edits, choose a writing style, use per-application profiles, dictionary entries, voice templates, search and replacement. Export text as TXT. Optional local Ollama processing requires a separately configured local model. History can be enabled with a configurable retention period.

## Privacy

- Core recognition runs locally after model installation; no OpenAI API key is required.
- Dictation audio is processed in memory; history is disabled by default.
- Settings and operational logs stay on the computer. New logs exclude dictated text.
- Standard insertion may modify the Windows clipboard; use the alternative mode when appropriate.
- Review diagnostic files for private information before sharing. See [SECURITY.md](SECURITY.md).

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

[Website and portfolio](https://dkoles.com/) · [Email](mailto:zeter11@gmail.com) · [Telegram](https://t.me/zeter1) · [LinkedIn](https://www.linkedin.com/in/zeter/) · [GitHub](https://github.com/zeter1)

**Social media**

[Facebook](https://www.facebook.com/zeter1) · [VK](https://vk.ru/zeter1) · [Instagram](https://www.instagram.com/zeter1992/) · [TenChat](https://tenchat.ru/zeter) · [X](https://x.com/zeter1) · [Threads](https://www.threads.com/@zeter1992) · [OK](https://ok.ru/zeter1) · [Telegram group](https://t.me/zeterchat)

[Software releases](https://github.com/zeter1/ZeTer-VoiceFlow/releases)

### License

The project is not distributed under an open-source license. Source code is published for portfolio review, implementation study and code review. Third-party component licenses remain applicable.

<p align="center"><strong>ZeTer VoiceFlow — turn your voice into text.</strong></p>
