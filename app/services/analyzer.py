import time
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types

from app.schemas.coaching import ClipMetadata, CoachingFeedback

load_dotenv()
SYSTEM_PROMPT = Path("prompts/rubric_v1.md").read_text(encoding="utf-8")
client = genai.Client()  # Reads GEMINI_API_KEY from env


def analyze_clip(video_path: Path, metadata: ClipMetadata) -> CoachingFeedback:
    uploaded = client.files.upload(file=str(video_path))

    # Wait until Gemini finishes processing the video
    while uploaded.state.name == "PROCESSING":
        time.sleep(2)
        uploaded = client.files.get(name=uploaded.name)
    if uploaded.state.name == "FAILED":
        raise RuntimeError(f"Video processing failed: {uploaded.name}")

    user_prompt = (
        f"Analyze this FC 27 clip using these metadata values:\n"
        f"- kit_color: {metadata.kit_color}\n"
        f"- attacking_direction: {metadata.attacking_direction.value}\n"
        f"- match_mode: {metadata.match_mode or 'unspecified'}\n"
        f"- clip_duration_sec: {metadata.clip_duration_sec:.2f}\n"
    )

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=[uploaded, user_prompt],
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=CoachingFeedback,
                temperature=0.2,  # Low temperature for consistent coaching
            ),
        )
    finally:
        # Clean up remote file so storage doesn't pile up
        client.files.delete(name=uploaded.name)

    # Critical step: enforce real clip bounds using Pydantic context
    return CoachingFeedback.model_validate_json(
        response.text,
        context={"clip_duration_sec": metadata.clip_duration_sec},
    )