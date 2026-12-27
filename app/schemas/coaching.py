from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field, ValidationInfo, model_validator


class AttackingDirection(str, Enum):
    LEFT_TO_RIGHT = "left_to_right"
    RIGHT_TO_LEFT = "right_to_left"


class MistakeCategory(str, Enum):
    OVERCOMMITTING_LUNGE = "overcommitting_lunge"
    PULLED_CB_OUT_OF_SHAPE = "pulled_cb_out_of_shape"
    LATE_OR_WRONG_PLAYER_SWITCH = "late_or_wrong_player_switch"
    PASSIVE_AI_RELIANCE = "passive_ai_reliance"
    UNMARKED_CUTBACK_OR_RUNNER = "unmarked_cutback_or_runner"
    BAD_BUILD_UP_TURNOVER = "bad_build_up_turnover"
    POOR_KEEPER_OR_SHOT_BLOCK = "poor_keeper_or_shot_block"
    NO_MISTAKE = "no_mistake"


class ClipMetadata(BaseModel):
    """User-supplied metadata sent alongside the video clip."""

    kit_color: str = Field(
        ...,
        min_length=2,
        max_length=40,
        description="Primary jersey color of the user's defending team.",
    )
    attacking_direction: AttackingDirection = Field(
        ...,
        description="Direction the user's team attacks in the clip.",
    )
    match_mode: Optional[str] = Field(
        default=None,
        max_length=40,
        description="Optional FC 27 mode (e.g., Ultimate Team, Clubs, Seasons).",
    )
    clip_duration_sec: float = Field(
        ...,
        gt=0.0,
        le=60.0,
        description="Exact clip duration measured via ffprobe/ffmpeg.",
    )


class CoachingFeedback(BaseModel):
    """
    Exact structured output contract returned by the VLM.

    To validate timestamps against the real clip duration, pass context:
        CoachingFeedback.model_validate_json(
            raw_json,
            context={"clip_duration_sec": metadata.clip_duration_sec},
        )
    """

    mistake_category: MistakeCategory
    severity: Literal["low", "medium", "high"]
    pause_at_sec: float = Field(..., ge=0.0)
    storyboard_timestamps: list[float] = Field(
        ...,
        min_length=3,
        max_length=3,
        description="Three strictly increasing timestamps in seconds: [setup, error, consequence].",
    )
    timeline_observation: str = Field(
        ...,
        min_length=20,
        description="Factual, timestamped play-by-play written before judging the mistake.",
    )
    short_label: str = Field(
        ...,
        min_length=3,
        max_length=60,
        description="Short headline for the feedback card.",
    )
    why_it_was_bad: str = Field(
        ...,
        min_length=10,
        max_length=400,
        description="Concise explanation of why the action led to the chance or goal.",
    )
    controller_cue: str = Field(
        ...,
        min_length=10,
        max_length=300,
        description="Concrete FC 27 input or manual habit fix.",
    )
    drill_focus: str = Field(
        ...,
        min_length=10,
        max_length=250,
        description="Single focus point to practice next match.",
    )
    voiceover_line: Optional[str] = Field(
        default=None,
        max_length=220,
        description="Optional single natural spoken sentence.",
    )
    confidence: float = Field(..., ge=0.0, le=1.0)

    @model_validator(mode="after")
    def validate_timestamps(self, info: ValidationInfo) -> "CoachingFeedback":
        setup, error, consequence = self.storyboard_timestamps

        if any(ts < 0.0 for ts in self.storyboard_timestamps):
            raise ValueError("All storyboard_timestamps must be >= 0.0 seconds.")

        if not (setup < error < consequence):
            raise ValueError(
                "storyboard_timestamps must be strictly increasing: [setup, error, consequence]."
            )

        ctx = info.context or {}
        clip_duration = ctx.get("clip_duration_sec")

        if clip_duration is not None:
            if clip_duration <= 0:
                raise ValueError("Context clip_duration_sec must be > 0.")

            if self.pause_at_sec > clip_duration:
                raise ValueError(
                    f"pause_at_sec ({self.pause_at_sec}) exceeds clip duration ({clip_duration}s)."
                )

            out_of_range = [ts for ts in self.storyboard_timestamps if ts > clip_duration]
            if out_of_range:
                raise ValueError(
                    f"storyboard_timestamps {out_of_range} exceed clip duration ({clip_duration}s)."
                )

        return self


class AnalyzeClipResponse(BaseModel):
    """Optional API wrapper bundling metadata and validated feedback."""

    metadata: ClipMetadata
    feedback: CoachingFeedback