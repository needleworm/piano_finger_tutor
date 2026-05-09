from __future__ import annotations

from collections import defaultdict
from typing import Literal

from .models import Hand, NoteEvent

SplitStrategy = Literal["auto", "staff", "pitch"]


def split_hands(
    events: list[NoteEvent],
    strategy: SplitStrategy = "auto",
    middle_c: int = 60,
) -> list[NoteEvent]:
    """Assign each note to left or right hand.

    Strategy order for ``auto``:
    1. MusicXML staff metadata, if available: staff 1 = right, staff 2 = left.
    2. Part metadata, if the score has two obvious parts: part 0 = right, part 1 = left.
    3. Pitch threshold with a simple chord split around middle C.
    """

    if strategy not in {"auto", "staff", "pitch"}:
        raise ValueError("strategy must be one of: auto, staff, pitch")

    use_staff = strategy in {"auto", "staff"} and any(e.staff is not None for e in events)
    if use_staff:
        for e in events:
            if e.staff == 1:
                e.hand = "right"
            elif e.staff == 2:
                e.hand = "left"
        if all(e.hand is not None for e in events) or strategy == "staff":
            _fill_missing_by_pitch(events, middle_c=middle_c)
            return events

    part_indices = sorted({e.part_index for e in events})
    use_parts = strategy == "auto" and len(part_indices) == 2
    if use_parts:
        right_part, left_part = part_indices[0], part_indices[1]
        for e in events:
            if e.hand is None:
                e.hand = "right" if e.part_index == right_part else "left"
        return events

    _fill_missing_by_pitch(events, middle_c=middle_c)
    _split_cross_staff_chords(events, middle_c=middle_c)
    return events


def _fill_missing_by_pitch(events: list[NoteEvent], middle_c: int) -> None:
    for e in events:
        if e.hand is None:
            e.hand = "right" if e.midi >= middle_c else "left"


def _split_cross_staff_chords(events: list[NoteEvent], middle_c: int) -> None:
    """Split very wide single-staff sonorities between hands.

    If a chord spans below and above middle C and no staff metadata was present,
    pitch-threshold assignment tends to be more useful than assigning the whole
    sonority to one hand.
    """

    groups: dict[tuple[float, int | None], list[NoteEvent]] = defaultdict(list)
    for e in events:
        groups[(round(e.onset, 5), e.chord_index)].append(e)

    for group in groups.values():
        if len(group) < 2:
            continue
        low = min(n.midi for n in group)
        high = max(n.midi for n in group)
        if low < middle_c <= high:
            for n in group:
                n.hand = "right" if n.midi >= middle_c else "left"


def hand_label(hand: Hand) -> str:
    return "RH" if hand == "right" else "LH"
