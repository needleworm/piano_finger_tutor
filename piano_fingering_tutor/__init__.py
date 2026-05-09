from __future__ import annotations

from .models import FingeringOptions, MeasureDifficulty, NoteEvent, PipelineResult
from .pipeline import annotate_score

__all__ = [
    "FingeringOptions",
    "MeasureDifficulty",
    "NoteEvent",
    "PipelineResult",
    "annotate_score",
]

__version__ = "0.1.0"
