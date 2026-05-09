from __future__ import annotations

from collections import defaultdict

from .fingering import finger_axis
from .models import Hand, MeasureDifficulty, NoteEvent


def analyze_difficulty(events: list[NoteEvent]) -> list[MeasureDifficulty]:
    """Compute simple explainable measure-level difficulty scores.

    This is deliberately heuristic. The package is designed so these metrics can
    later be validated against teacher/student ratings in a paper.
    """

    by_measure_hand: dict[tuple[int, Hand], list[NoteEvent]] = defaultdict(list)
    for event in events:
        if event.hand is None:
            continue
        by_measure_hand[(event.measure, event.hand)].append(event)

    difficulties: list[MeasureDifficulty] = []
    for (measure, hand), measure_events in sorted(by_measure_hand.items()):
        sorted_events = sorted(measure_events, key=lambda e: (e.onset, e.midi, e.source_order))
        note_count = len(sorted_events)
        chord_sizes = _chord_sizes(sorted_events)
        max_chord_size = max(chord_sizes) if chord_sizes else 1
        max_leap, awkward_moves, reasons = _movement_features(sorted_events, hand)

        density_component = min(note_count, 24) * 1.4
        leap_component = min(max_leap, 24) * 1.2
        chord_component = max(0, max_chord_size - 1) * 7.0
        awkward_component = awkward_moves * 5.5
        black_thumb_count = sum(1 for e in sorted_events if e.fingering == 1 and e.is_black_key)
        black_thumb_component = black_thumb_count * 3.0

        score = min(
            100.0,
            5.0
            + density_component
            + leap_component
            + chord_component
            + awkward_component
            + black_thumb_component,
        )

        if note_count >= 16:
            reasons.append("high note density")
        if max_leap >= 12:
            reasons.append("large leaps")
        if max_chord_size >= 4:
            reasons.append("large chord shapes")
        if black_thumb_count:
            reasons.append("thumb on black keys")
        if not reasons:
            reasons.append("moderate hand movement")

        difficulties.append(
            MeasureDifficulty(
                measure=measure,
                hand=hand,
                score=score,
                note_count=note_count,
                max_leap=max_leap,
                max_chord_size=max_chord_size,
                awkward_moves=awkward_moves,
                reasons=sorted(set(reasons)),
            )
        )

    return difficulties


def top_difficult_measures(
    difficulties: list[MeasureDifficulty],
    limit: int = 8,
    min_score: float = 35.0,
) -> list[MeasureDifficulty]:
    selected = [d for d in difficulties if d.score >= min_score]
    return sorted(selected, key=lambda d: d.score, reverse=True)[:limit]


def _chord_sizes(events: list[NoteEvent]) -> list[int]:
    grouped: dict[float, list[NoteEvent]] = defaultdict(list)
    for event in events:
        grouped[round(event.onset, 5)].append(event)
    return [len(v) for v in grouped.values()]


def _movement_features(events: list[NoteEvent], hand: Hand) -> tuple[int, int, list[str]]:
    monophonic = _representative_melody(events)
    max_leap = 0
    awkward = 0
    reasons: list[str] = []

    for prev, curr in zip(monophonic, monophonic[1:], strict=False):
        if prev.fingering is None or curr.fingering is None:
            continue
        pitch_delta = curr.midi - prev.midi
        axis_delta = finger_axis(curr.fingering, hand) - finger_axis(prev.fingering, hand)
        leap = abs(pitch_delta)
        max_leap = max(max_leap, leap)

        if prev.fingering == curr.fingering and pitch_delta != 0:
            awkward += 1
            reasons.append("same finger on moving notes")
        if pitch_delta * axis_delta < 0 and leap > 1:
            awkward += 1
            reasons.append("finger crossing")
        if {prev.fingering, curr.fingering} == {4, 5} and leap > 2:
            awkward += 1
            reasons.append("weak-finger stretch")
        if leap >= 12:
            awkward += 1
            reasons.append("large leaps")

    return max_leap, awkward, reasons


def _representative_melody(events: list[NoteEvent]) -> list[NoteEvent]:
    """Pick one representative event per onset for movement analysis.

    RH uses the top note, LH uses the bottom note by default. This catches common
    movement difficulty without over-counting every chord member.
    """

    by_onset: dict[float, list[NoteEvent]] = defaultdict(list)
    for event in events:
        by_onset[round(event.onset, 5)].append(event)

    reps: list[NoteEvent] = []
    for onset, group in sorted(by_onset.items()):
        hand = group[0].hand or "right"
        if hand == "right":
            reps.append(max(group, key=lambda e: (e.midi, e.source_order)))
        else:
            reps.append(min(group, key=lambda e: (e.midi, -e.source_order)))
    return reps
