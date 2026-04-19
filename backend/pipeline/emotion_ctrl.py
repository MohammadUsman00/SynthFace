"""Emotion presets as numeric biases (used for logging + future FOMM latent hooks)."""

from typing import Any

_PRESETS: dict[str, dict[str, float]] = {
    "neutral": {"mouth": 0.0, "brow": 0.0, "eye": 0.0},
    "happy": {"mouth": 0.35, "brow": 0.1, "eye": 0.15},
    "sad": {"mouth": -0.2, "brow": -0.15, "eye": -0.05},
    "surprised": {"mouth": 0.1, "brow": 0.35, "eye": 0.25},
    "angry": {"mouth": -0.15, "brow": 0.2, "eye": 0.1},
    "fearful": {"mouth": -0.05, "brow": 0.15, "eye": 0.2},
}


def emotion_vector(name: str) -> dict[str, float]:
    return dict(_PRESETS.get(name.lower(), _PRESETS["neutral"]))


def scale_vector(vec: dict[str, float], intensity: float) -> dict[str, float]:
    """intensity 0–100."""
    s = max(0.0, min(1.0, float(intensity) / 100.0))
    return {k: v * s for k, v in vec.items()}


def summarize_for_metadata(emotion: str, intensity: float) -> dict[str, Any]:
    v = scale_vector(emotion_vector(emotion), intensity)
    return {"emotion": emotion, "intensity": intensity, "vector": v}
