from __future__ import annotations

from pathlib import Path
from typing import Any

from .models import NoteEvent


class ScoreParseError(RuntimeError):
    pass


def _require_music21() -> Any:
    try:
        import music21  # type: ignore
    except Exception as exc:  # pragma: no cover - depends on optional runtime env
        raise ScoreParseError(
            "music21 is required to parse MIDI/MusicXML files. Install with: pip install music21"
        ) from exc
    return music21


def load_music21_score(path: str | Path) -> Any:
    music21 = _require_music21()
    score_path = Path(path)
    if not score_path.exists():
        raise FileNotFoundError(f"Input score does not exist: {score_path}")
    try:
        return music21.converter.parse(str(score_path))
    except Exception as exc:  # pragma: no cover - depends on music21 parser behavior
        raise ScoreParseError(f"Could not parse score: {score_path}") from exc


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return default


def _get_offset_in_score(element: Any, score: Any) -> float:
    try:
        return _safe_float(element.getOffsetInHierarchy(score))
    except Exception:
        return _safe_float(getattr(element, "offset", 0.0))


def _get_staff(element: Any) -> int | None:
    for attr in ("staffNumber", "staff", "staffNum"):
        value = getattr(element, attr, None)
        if value is not None:
            try:
                return int(value)
            except Exception:
                return None
    return None


def parse_score(path: str | Path) -> list[NoteEvent]:
    """Parse MIDI/MusicXML into normalized note events.

    The output order is stable and follows the source score traversal order. Chord
    members receive the same onset and chord index while still being represented
    as individual events.
    """

    music21 = _require_music21()
    score = load_music21_score(path)
    parts = list(score.parts) if getattr(score, "parts", None) else [score]

    events: list[NoteEvent] = []
    source_order = 0
    chord_index = 0

    for part_index, part in enumerate(parts):
        measures = list(part.getElementsByClass(music21.stream.Measure))
        if not measures:
            measures = [part]

        for measure_idx, measure in enumerate(measures, start=1):
            measure_number = getattr(measure, "measureNumber", None) or measure_idx
            try:
                measure_number = int(measure_number)
            except Exception:
                measure_number = measure_idx

            for element in measure.recurse().notes:
                onset = _get_offset_in_score(element, score)
                duration = _safe_float(getattr(element, "quarterLength", 0.0), 0.0)
                staff = _get_staff(element)
                voice = str(getattr(element, "voice", "")) or None

                if isinstance(element, music21.note.Note):
                    events.append(
                        NoteEvent(
                            id=f"n{source_order}",
                            onset=onset,
                            duration=duration,
                            midi=int(element.pitch.midi),
                            pitch_name=str(element.pitch.nameWithOctave),
                            measure=measure_number,
                            part_index=part_index,
                            staff=staff,
                            voice=voice,
                            source_order=source_order,
                        )
                    )
                    source_order += 1

                elif isinstance(element, music21.chord.Chord):
                    # music21 chord pitches are not guaranteed to be low-to-high in all imports.
                    pitches = sorted(element.pitches, key=lambda p: int(p.midi))
                    for member_index, pitch in enumerate(pitches):
                        events.append(
                            NoteEvent(
                                id=f"n{source_order}",
                                onset=onset,
                                duration=duration,
                                midi=int(pitch.midi),
                                pitch_name=str(pitch.nameWithOctave),
                                measure=measure_number,
                                part_index=part_index,
                                staff=staff,
                                voice=voice,
                                chord_index=chord_index,
                                chord_member_index=member_index,
                                source_order=source_order,
                            )
                        )
                        source_order += 1
                    chord_index += 1

    if not events:
        raise ScoreParseError(f"No notes found in score: {path}")

    return events
