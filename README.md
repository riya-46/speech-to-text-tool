# Speech-to-Text Transcription Tool

A simple command-line tool that converts audio recordings into text using
Python's `SpeechRecognition` library.

## Setup

1. **Create and activate a virtual environment** (recommended):
   ```bash
   python -m venv venv
   venv\Scripts\activate        # Windows
   source venv/bin/activate     # macOS/Linux
   ```

2. **Install Python packages:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Install ffmpeg** (required by `pydub` to handle formats other than `.wav`,
   e.g. `.mp3`, `.m4a`, `.ogg`):
   - Windows: `winget install ffmpeg` (or download manually from
     https://www.gyan.dev/ffmpeg/builds/ and add the `bin` folder to PATH)
   - macOS: `brew install ffmpeg`
   - Ubuntu/Debian: `sudo apt install ffmpeg`

4. **(Optional) Offline mode:** if you want transcription without an internet
   connection, install the Sphinx engine:
   ```bash
   pip install pocketsphinx
   ```

## Usage

Transcribe a single file and print to the console:
```bash
python speech_to_text.py recording.wav
```

Save the transcript to a file:
```bash
python speech_to_text.py recording.mp3 -o transcript.txt
```

Transcribe several files at once:
```bash
python speech_to_text.py call1.wav call2.wav call3.wav -o all_transcripts.txt
```

Transcribe a longer recording (splits into 30s chunks, recommended for
anything over ~1 minute, since the default engine struggles with long
single-pass audio):
```bash
python speech_to_text.py meeting.wav --chunked -o meeting_transcript.txt
```

Use the offline engine instead of Google's free API:
```bash
python speech_to_text.py recording.wav -e sphinx
```

Specify a language (default is `en-US`):
```bash
python speech_to_text.py interview.wav -l es-ES
```

## How it works

- **Engine: `google` (default)** — uses SpeechRecognition's built-in free
  wrapper around Google's Web Speech API. No API key needed, but it requires
  an internet connection and isn't intended for heavy production use (rate
  limits apply).
- **Engine: `sphinx`** — uses CMU Sphinx via `pocketsphinx`, runs entirely
  offline, English only, generally less accurate than Google's engine.
- Non-WAV files are automatically converted to WAV via `pydub`/`ffmpeg`
  before recognition, since `SpeechRecognition` natively reads WAV/AIFF/FLAC.
- `--chunked` splits audio into 30-second segments so long recordings don't
  fail or time out, and chunks that can't be understood are marked
  `[inaudible]` rather than stopping the whole job.

## Project Setup Log

This documents the exact steps followed to set up and test the tool on a
Windows machine, for future reference.

| Step | Action | Notes |
|------|--------|-------|
| 1 | Verified Python installation (`python --version`) | Python 3.9–3.12 recommended; 3.11 used here |
| 2 | Created project folder `SpeechToText` | Inside `AI_ML_Projects` |
| 3 | Created a virtual environment: `python -m venv venv` | Keeps dependencies isolated from system Python |
| 4 | Activated venv: `venv\Scripts\activate` | Confirmed by `(venv)` prefix in terminal |
| 5 | Added `speech_to_text.py`, `requirements.txt`, `README.md` to the folder | |
| 6 | Installed dependencies: `pip install -r requirements.txt` | Installed `SpeechRecognition`, `pydub`, and their sub-dependencies |
| 7 | Installed ffmpeg: `winget install ffmpeg` | Required restarting the terminal for PATH changes to apply |
| 8 | Verified ffmpeg: `ffmpeg -version` | Confirmed working install with libvorbis, libmp3lame, etc. enabled |
| 9 | Tested with a sample `.ogg` recording: `python speech_to_text.py test.ogg` | Ran successfully, file converted and transcribed |

## Known Issues / Limitations

- **Hinglish / code-mixed speech accuracy is low (~60%) with the default
  `google` engine.** The free Google Web Speech API expects a single
  language per request (set via `-l`, default `en-US`). It does not handle
  code-switching well — when a sentence mixes Hindi and English, words from
  the "wrong" language are frequently misheard or transcribed phonetically
  as nonsense English. Switching the language code to `hi-IN` does not fully
  fix this either, since it would then mis-transcribe the English portions
  instead. There is no dedicated "Hinglish" mode in Google's free API.
- Background noise reduces accuracy; `adjust_for_ambient_noise` is called
  automatically but isn't a substitute for a clean recording.
- The `google` engine has informal rate limits and isn't meant for heavy
  production use.
- The `sphinx` (offline) engine only supports English and is generally less
  accurate than the `google` engine.

## Future Plans: Migrating to Whisper

**Decision:** For now, the tool continues to use the `google` engine
(simpler setup, no extra dependencies, kept as the default for this stage
of the project). A planned upgrade to **OpenAI's Whisper** (`openai-whisper`
package) is tracked for later, once accuracy on Hinglish/code-mixed audio
becomes a priority.

**Why Whisper:**
- Whisper was trained on a large amount of multilingual and code-switched
  audio, so it handles Hindi-English mixed sentences far more reliably than
  Google's free API, which assumes one fixed language per request.
- It runs **fully offline** after the model is downloaded once — no
  dependency on an internet connection or third-party API limits at
  inference time.
- It's generally more robust to background noise, accents, and longer
  recordings than both `google` and `sphinx`.

**Trade-offs to plan for before switching:**
- Heavier install (~2–3 GB, pulls in PyTorch).
- Slower per-file processing, especially on CPU-only machines.
- First run downloads the model file, which takes time depending on model
  size (`tiny`, `base`, `small`, `medium`, `large` — larger = more accurate,
  slower).

**Planned migration steps (not yet implemented):**
1. Add `openai-whisper` to `requirements.txt` (optional/extra dependency).
2. Add a new `-e whisper` engine option in `speech_to_text.py`, using
   `whisper.load_model()` and `model.transcribe()` instead of the
   `SpeechRecognition` call.
3. Default to the `base` or `small` model for a balance of speed and
   accuracy; allow model size to be configurable via a CLI flag.
4. Benchmark transcription accuracy on the same Hinglish test recordings
   used to evaluate the `google` engine, to confirm the improvement before
   making Whisper the default.