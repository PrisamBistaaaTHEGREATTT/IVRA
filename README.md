# IVRA — Iron Voice Recognising Agent

## Phase 2: modular offline Windows voice assistant

IVRA Phase 2 keeps the Phase 1 desktop features and replaces the single-file implementation with a modular runtime and reproducible Jupyter evaluation notebooks.

### What is preserved

- Offline microphone listening with the **IVRA** wake word.
- Approved app launching: Notepad, Calculator, Paint, and File Explorer.
- Mouse actions: click, double-click, right-click, scroll up, and scroll down.
- Keyboard actions: Enter, Escape, copy, paste, save, and switch window.
- Voice typing with `IVRA type ...`.
- Spoken feedback using `pyttsx3`.
- Tkinter Start Listening / Stop Listening / Exit interface.
- PyAutoGUI emergency failsafe (move the mouse to the top-left corner).

### Speech recognition design

The default engine is **Faster-Whisper `small.en` on CPU with INT8 compute**. It is an offline English model once downloaded. The model is cached below `models/faster-whisper/`; the first setup/launch needs internet access to download the model, but speech transcription does not require a cloud API.

The runtime captures complete utterances using configurable silence-based endpoint detection, then transcribes each utterance. This is a deliberate trade-off: Whisper is used on complete phrases rather than pretending it is a low-latency streaming decoder. The `small.en` model is a practical first accuracy/CPU balance, not a promise of perfect recognition. Use the evaluation notebooks and your own microphone samples to judge it.

The original Vosk engine is retained as an optional fallback. To install it, run `download_vosk_model.bat`, then set `IVRA_ASR_BACKEND=vosk` in `.env`. Vosk is not downloaded by the default setup.

### Requirements

- Windows 10 or 11, 64-bit.
- Python 3.10–3.13 (Python 3.11 is the preferred compatibility target).
- A working microphone and speakers/headphones.
- Internet once for package installation and the initial model download.
- Several hundred MB of disk space for the default speech model, plus the Python environment.

### Setup

1. Extract the project ZIP to a writable folder such as Documents. Do not run it inside the ZIP preview.
2. Double-click `setup.bat`.
3. Let the installer create `.venv` and install requirements. Accept the optional model download prompt to pre-cache `small.en`.
4. Double-click `launch.bat`.
5. Press **Start Listening**.
6. Speak a command beginning with IVRA, for example:
   - `IVRA open Notepad`
   - `IVRA open Calculator`
   - `IVRA click`
   - `IVRA double click`
   - `IVRA right click`
   - `IVRA scroll down`
   - `IVRA type hello from IVRA`
   - `IVRA save`
   - `IVRA switch window`
   - `IVRA stop listening`

To open the notebooks, run `notebooks.bat` after setup.

### Configuration

Setup copies `.env.example` to `.env`. Useful settings:

| Variable | Default | Purpose |
|---|---|---|
| `IVRA_ASR_BACKEND` | `faster-whisper` | Select recognition backend (`faster-whisper` or `vosk`) |
| `IVRA_WHISPER_MODEL` | `small.en` | Whisper model size/name |
| `IVRA_WHISPER_COMPUTE_TYPE` | `int8` | CPU quantization mode |
| `IVRA_WHISPER_CPU_THREADS` | `6` | CPU threads used by CTranslate2 |
| `IVRA_WHISPER_BEAM_SIZE` | `5` | Search width; higher can be slower |
| `IVRA_AUDIO_DEVICE` | empty | Microphone device name or index; empty uses system default |
| `IVRA_MIN_SPEECH_RMS` | `450` | Minimum energy threshold for voice start |
| `IVRA_SILENCE_MS` | `850` | Silence duration that ends an utterance |
| `IVRA_LOG_TRANSCRIPTS` | `false` | Write recognized speech to logs; off by default |

Restart IVRA after changing `.env`.

### Repository layout

```text
IVRA_Phase2/
├── notebooks/                 # Experiments, benchmarking, reports
├── src/ivra/
│   ├── audio/                 # Microphone segmentation and WAV helpers
│   ├── speech/                # Faster-Whisper and optional Vosk engines
│   ├── commands/              # Wake-word and command parser
│   ├── actions/               # Approved Windows actions
│   ├── feedback/              # Text-to-speech worker
│   ├── ui/                    # Tkinter desktop interface
│   ├── config.py              # Environment configuration
│   └── evaluation.py          # Word-error-rate calculation
├── tests/                     # Automated unit tests
├── data/evaluation/           # Evaluation manifest and results
├── models/                    # Downloaded model files (not committed)
├── main.py
├── setup.bat
├── launch.bat
└── requirements.txt
```

### Notebook workflow

1. `00_environment_setup.ipynb` — confirm Python, dependencies, and configuration.
2. `01_audio_exploration.ipynb` — inspect available microphones and audio capture settings.
3. `02_speech_model_benchmark.ipynb` — compare installed recognition engines against a local test manifest.
4. `03_wake_word_testing.ipynb` — test the explicit IVRA wake-word parser.
5. `04_command_recognition.ipynb` — inspect command interpretation and safe unknown-command handling.
6. `05_performance_report.ipynb` — visualize word error rate and latency results.

To run real benchmarks, place your own consented recordings in `data/samples/` as mono, 16-bit PCM WAV files at 16 kHz. Copy `data/evaluation/test_manifest.example.csv` to `data/evaluation/test_manifest.csv` and add columns `audio_path,reference`. Paths in the manifest are relative to the project root. Keep recordings local and do not commit them.

### Tests

```bat
.venv\Scripts\python.exe -m pytest
```

The tests cover parsing, wake-word gating, audio segmentation, allowlisted desktop actions, WAV validation, and WER calculation. They do not simulate the actual Windows GUI or microphone hardware.

### Safety and privacy

- Only the four listed applications can be launched. Speech is never passed to a shell.
- Mouse and keyboard actions affect the currently focused application. Be careful when using click, paste, and voice typing.
- Move the mouse to the top-left corner to trigger PyAutoGUI's emergency failsafe.
- The application does not save microphone recordings.
- Transcript logging is disabled by default. Do not enable it on shared computers unless you are comfortable storing spoken text in local logs.
- The application has no cloud speech API, user account, database, or external command endpoint.

### Known limits

- Noise-based segmentation may need microphone-specific threshold tuning. Check `.env` if quiet speech is missed or background noise repeatedly triggers capture.
- Whisper transcription is not instantaneous. Shorter utterance pauses can reduce latency but may cut off speech; longer pauses can increase response time.
- `small.en` is English-only. It is not configured for reliable Nepali/English code-switching.
- Actual accuracy and latency must be measured on the target Windows laptop and microphone.
- PyInstaller packaging is intentionally deferred until the runtime and model downloads are validated on Windows.

### Troubleshooting

- **Model download failed:** rerun `setup.bat`, or run `.venv\Scripts\python.exe -m ivra.download_models` from the project folder.
- **Microphone unavailable:** check Windows microphone permissions, select the correct input device in `.env`, and restart IVRA.
- **Speech gets cut off:** increase `IVRA_SILENCE_MS` (for example, 1000–1100).
- **Background noise starts transcription:** increase `IVRA_MIN_SPEECH_RMS` or `IVRA_NOISE_MULTIPLIER`.
- **Recognition response is too slow:** try `base.en` in `.env` for lower CPU cost, or reduce `IVRA_WHISPER_BEAM_SIZE` to 3. Compare accuracy before keeping the change.
- **Vosk fallback fails:** install the optional dependency/model using `download_vosk_model.bat` and set `IVRA_ASR_BACKEND=vosk`.
- **Startup errors:** inspect `logs/ivra.log`.
