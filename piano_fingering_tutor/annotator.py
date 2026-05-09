from __future__ import annotations

from pathlib import Path
from typing import Any

from .models import NoteEvent
from .parser import load_music21_score


class AnnotationError(RuntimeError):
    pass


def annotate_musicxml(
    input_path: str | Path,
    events: list[NoteEvent],
    output_path: str | Path,
    *,
    add_lyrics_fallback: bool = True,
) -> Path:
    """Write a MusicXML score with fingering annotations.

    The implementation tries to use MusicXML technical fingering via music21
    articulations. For maximum renderer compatibility, it can also add the same
    number as a lyric fallback. MuseScore usually displays technical fingering
    above/beside notes; lyrics are visible even if a renderer ignores technical
    tags.
    """

    score = load_music21_score(input_path)
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    # Keep the same traversal order as parser.parse_score.
    ordered_events = sorted(events, key=lambda e: e.source_order)
    event_idx = 0

    try:
        from music21 import articulations, chord, expressions, note  # type: ignore
    except Exception as exc:  # pragma: no cover
        raise AnnotationError("music21 annotation modules could not be imported.") from exc

    for element in score.recurse().notes:
        if isinstance(element, note.Note):
            if event_idx >= len(ordered_events):
                break
            event = ordered_events[event_idx]
            _attach_single_fingering(element, event.fingering, articulations, expressions)
            if add_lyrics_fallback and event.fingering is not None:
                element.lyric = str(event.fingering)
            event_idx += 1

        elif isinstance(element, chord.Chord):
            chord_events = ordered_events[event_idx : event_idx + len(element.pitches)]
            # Parser sorted chord pitches low-to-high. Use the same order for display.
            chord_events = sorted(chord_events, key=lambda e: (e.midi, e.source_order))
            text = "-".join(str(e.fingering or "?") for e in chord_events)

            # music21 cannot always serialize per-chord-member technical fingering
            # consistently, so attach a compact chord-level text label as well.
            _attach_chord_label(element, text, expressions)
            if add_lyrics_fallback:
                element.lyric = text
            event_idx += len(element.pitches)

    try:
        score.write("musicxml", fp=str(output))
    except Exception as exc:  # pragma: no cover - depends on music21 writer env
        raise AnnotationError(f"Could not write annotated MusicXML: {output}") from exc

    return output


def _attach_single_fingering(element: Any, fingering: int | None, articulations: Any, expressions: Any) -> None:
    if fingering is None:
        return
    attached = False
    try:
        fingering_obj = articulations.Fingering(str(fingering))
        # Some music21 versions support placement, some ignore it.
        try:
            fingering_obj.placement = "above"
        except Exception:
            pass
        element.articulations.append(fingering_obj)
        attached = True
    except Exception:
        attached = False

    if not attached:
        try:
            text = expressions.TextExpression(str(fingering))
            text.placement = "above"
            element.expressions.append(text)
        except Exception:
            # Lyric fallback is handled by caller.
            pass


def _attach_chord_label(element: Any, text_value: str, expressions: Any) -> None:
    try:
        text = expressions.TextExpression(text_value)
        text.placement = "above"
        element.expressions.append(text)
    except Exception:
        pass
