from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

Hand = Literal["left", "right"]
SkillLevel = Literal["beginner", "intermediate", "advanced"]
HandSize = Literal["small", "medium", "large"]

BLACK_KEY_PITCH_CLASSES = {1, 3, 6, 8, 10}


@dataclass(slots=True)
class NoteEvent:
    """A normalized note event extracted from a MIDI or MusicXML score.

    The package treats every chord member as a separate ``NoteEvent`` so that
    individual fingers can be assigned even when the input score stores a chord
    as one MusicXML/MIDI object.
    """

    id: str
    onset: float
    duration: float
    midi: int
    pitch_name: str
    measure: int
    part_index: int = 0
    staff: int | None = None
    voice: str | None = None
    hand: Hand | None = None
    fingering: int | None = None
    chord_index: int | None = None
    chord_member_index: int | None = None
    source_order: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def pitch_class(self) -> int:
        return self.midi % 12

    @property
    def is_black_key(self) -> bool:
        return self.pitch_class in BLACK_KEY_PITCH_CLASSES

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class NoteGroup:
    """Notes occurring at approximately the same onset for one hand."""

    onset: float
    hand: Hand
    notes: list[NoteEvent]

    @property
    def measure(self) -> int:
        if not self.notes:
            return 0
        return min(n.measure for n in self.notes)

    @property
    def min_midi(self) -> int:
        return min(n.midi for n in self.notes)

    @property
    def max_midi(self) -> int:
        return max(n.midi for n in self.notes)

    @property
    def size(self) -> int:
        return len(self.notes)


@dataclass(slots=True)
class FingeringOptions:
    skill_level: SkillLevel = "beginner"
    hand_size: HandSize = "medium"
    black_key_thumb_penalty: float = 3.5
    same_finger_move_penalty: float = 5.0
    crossing_penalty: float = 8.0
    large_leap_penalty: float = 8.0
    weak_finger_penalty: float = 1.2
    prefer_legato: bool = True
    max_candidates_per_group: int = 32

    @property
    def comfortable_span_semitones(self) -> int:
        return {"small": 10, "medium": 12, "large": 14}[self.hand_size]

    @property
    def skill_factor(self) -> float:
        """Lower value means the algorithm tolerates harder choices."""

        return {"beginner": 1.25, "intermediate": 1.0, "advanced": 0.85}[self.skill_level]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class MeasureDifficulty:
    measure: int
    hand: Hand
    score: float
    note_count: int
    max_leap: int
    max_chord_size: int
    awkward_moves: int
    reasons: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["score"] = round(self.score, 2)
        return data


@dataclass(slots=True)
class PipelineResult:
    input_path: str
    musicxml_path: str
    report_path: str
    guide_path: str | None = None
    pdf_path: str | None = None
    note_count: int = 0
    difficult_measures: list[MeasureDifficulty] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["difficult_measures"] = [m.to_dict() for m in self.difficult_measures]
        return data
