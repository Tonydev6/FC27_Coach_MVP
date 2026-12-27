# fc27-coach

Backend MVP that takes short (15–45s) EA Sports FC 27 gameplay clips of conceded goals and returns structured defensive coaching feedback.

Video-only analysis—no telemetry, no memory reading, no screen overlays. Built with FastAPI, Pydantic v2, `ffmpeg`/`ffprobe`, and the `google-genai` SDK.

## How it works

1. `POST /analyze` accepts a video upload plus basic metadata (`kit_color`, `attacking_direction`, optional `match_mode`).
2. `ffprobe` measures the actual clip duration before sending anything to the model.
3. The clip is uploaded to Gemini (`gemini-3.5-flash-lite`) with the system prompt in `prompts/rubric_v1.md`.
4. The model is required to write a factual `timeline_observation` first, then classify the primary mistake against a fixed enum (7 common conceding mistakes plus `no_mistake`).
5. The JSON response is re-validated with Pydantic v2 against the real `clip_duration_sec` to reject out-of-range or out-of-order timestamps before `ffmpeg` extracts the 3 storyboard frames.

## Project structure

```text
app/
├── main.py              # FastAPI app and POST /analyze endpoint
├── schemas/
│   └── coaching.py      # Pydantic v2 models and timestamp validation
└── services/
    ├── analyzer.py      # Gemini upload, inference, and cleanup
    └── video.py         # ffprobe duration check and ffmpeg frame extraction
prompts/
└── rubric_v1.md         # System prompt, FC 27 rubric, and few-shot examples


## Setup

### 1. Prerequisites

- Python 3.11+ (on Windows, check **"Add python.exe to PATH"** during installation)
- `ffmpeg` and `ffprobe` available on your `PATH`
  - **Windows:** install via `winget install -e --id Gyan.FFmpeg`, or extract `ffmpeg-release-essentials.zip` from [gyan.dev](https://www.gyan.dev/ffmpeg/builds/) and add its `bin` folder to your User `PATH`.
  - **macOS:** `brew install ffmpeg`
  - **Linux (Debian/Ubuntu):** `sudo apt install ffmpeg`
- A Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey)

Verify `ffmpeg` and `ffprobe` are reachable before running the server:

```bash
ffmpeg -version
ffprobe -version

run this 
python -m uvicorn app.main:app --reload