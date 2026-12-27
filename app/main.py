import shutil
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from app.schemas.coaching import AnalyzeClipResponse, AttackingDirection, ClipMetadata
from app.services.analyzer import analyze_clip
from app.services.video import extract_frame, get_video_duration

app = FastAPI(title="FC 27 Video Coach MVP")


@app.post("/analyze", response_model=AnalyzeClipResponse)
def analyze_endpoint(
    video: UploadFile = File(...),
    kit_color: str = Form(...),
    attacking_direction: AttackingDirection = Form(...),
    match_mode: Optional[str] = Form(default=None),
):
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        video_path = tmp_dir / (video.filename or "clip.mp4")

        with video_path.open("wb") as f:
            shutil.copyfileobj(video.file, f)

        try:
            duration = get_video_duration(video_path)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid video file: {e}")

        metadata = ClipMetadata(
            kit_color=kit_color,
            attacking_direction=attacking_direction,
            match_mode=match_mode,
            clip_duration_sec=duration,
        )

        feedback = analyze_clip(video_path, metadata)

        # Extract the 3 storyboard frames (save them to static/ or S3 in your app)
        for idx, ts in enumerate(feedback.storyboard_timestamps):
            extract_frame(video_path, ts, tmp_dir / f"frame_{idx}.jpg")

        return AnalyzeClipResponse(metadata=metadata, feedback=feedback)