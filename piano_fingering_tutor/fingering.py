from __future__ import annotations

from collections import defaultdict
from itertools import combinations
from math import inf

from .models import FingeringOptions, Hand, NoteEvent, NoteGroup

Assignment = dict[str, int]


def finger_axis(finger: int, hand: Hand) -> int:
    """Return a low-to-high keyboard axis for a finger.

    Right hand: thumb-to-pinky = 1..5 from low to high.
    Left hand: pinky-to-thumb = 1..5 from low to high, so we map 5->1, 1->5.
    """

    if finger < 1 or finger > 5:
        raise ValueError("finger must be 1..5")
    return finger if hand == "right" else 6 - finger


def group_notes(events: list[NoteEvent]) -> list[NoteGroup]:
    grouped: dict[tuple[str, float], list[NoteEvent]] = defaultdict(list)
    for event in events:
        if event.hand is None:
            raise ValueError("All events must have a hand before fingering. Run split_hands first.")
        grouped[(event.hand, round(event.onset, 5))].append(event)

    groups: list[NoteGroup] = []
    for (hand, onset), notes in grouped.items():
        sorted_notes = sorted(notes, key=lambda n: (n.midi, n.source_order))
        groups.append(NoteGroup(onset=onset, hand=hand, notes=sorted_notes))
    return sorted(groups, key=lambda g: (g.hand, g.onset, g.min_midi))


def _dedupe_assignments(assignments: list[Assignment]) -> list[Assignment]:
    seen: set[tuple[tuple[str, int], ...]] = set()
    out: list[Assignment] = []
    for assignment in assignments:
        key = tuple(sorted(assignment.items()))
        if key not in seen:
            out.append(assignment)
            seen.add(key)
    return out


def candidate_assignments(
    group: NoteGroup,
    options: FingeringOptions | None = None,
) -> list[Assignment]:
    """Generate plausible finger assignments for a note group.

    For chords, the candidate order respects normal piano geometry:
    - RH low-to-high notes usually use low-to-high fingers.
    - LH low-to-high notes usually use high-to-low finger numbers.
    """

    options = options or FingeringOptions()
    notes = sorted(group.notes, key=lambda n: (n.midi, n.source_order))
    n_notes = len(notes)
    if n_notes == 0:
        return []

    # Dense clusters beyond five notes are physically one-hand-unfriendly. We still
    # create a fallback assignment so downstream reporting can mark it difficult.
    if n_notes > 5:
        base = [1, 2, 3, 4, 5]
        if group.hand == "left":
            base = [5, 4, 3, 2, 1]
        extended = [base[min(i, 4)] for i in range(n_notes)]
        return [{note.id: finger for note, finger in zip(notes, extended, strict=False)}]

    if n_notes == 1:
        note = notes[0]
        # Order matters for DP tie-breaking. Prefer middle fingers for central notes,
        # avoid thumb on black keys for beginner-friendly output.
        preferred = [1, 2, 3, 4, 5]
        if note.is_black_key:
            preferred = [2, 3, 4, 1, 5]
        return [{note.id: f} for f in preferred]

    candidates: list[Assignment] = []
    for finger_combo in combinations([1, 2, 3, 4, 5], n_notes):
        ordered_fingers = sorted(finger_combo)
        if group.hand == "left":
            ordered_fingers = sorted(finger_combo, reverse=True)
        candidates.append({note.id: finger for note, finger in zip(notes, ordered_fingers, strict=True)})

    scored = sorted(
        candidates,
        key=lambda assignment: static_group_cost(group, assignment, options),
    )
    return _dedupe_assignments(scored[: options.max_candidates_per_group])


def static_group_cost(group: NoteGroup, assignment: Assignment, options: FingeringOptions) -> float:
    """Cost for using one assignment in isolation."""

    notes = sorted(group.notes, key=lambda n: (n.midi, n.source_order))
    cost = 0.0
    if len(notes) > 1:
        span = notes[-1].midi - notes[0].midi
        finger_span = abs(
            finger_axis(assignment[notes[-1].id], group.hand)
            - finger_axis(assignment[notes[0].id], group.hand)
        )
        ideal_span = max(1.0, finger_span * 2.7)
        cost += abs(span - ideal_span) * 0.45
        if span > options.comfortable_span_semitones:
            cost += (span - options.comfortable_span_semitones) * options.skill_factor * 2.0

        # Penalize awkwardly using weak fingers for the outer structural notes.
        outer_fingers = {assignment[notes[0].id], assignment[notes[-1].id]}
        if 4 in outer_fingers and 5 in outer_fingers and span > 7:
            cost += options.weak_finger_penalty * options.skill_factor

    for note in notes:
        finger = assignment[note.id]
        if finger == 1 and note.is_black_key:
            cost += options.black_key_thumb_penalty * options.skill_factor
        if finger == 5 and len(notes) == 1 and note.is_black_key:
            cost += 0.8 * options.skill_factor
        if finger in {4, 5}:
            cost += 0.2 * options.skill_factor

    return cost


def transition_cost(
    prev_group: NoteGroup,
    prev_assignment: Assignment,
    curr_group: NoteGroup,
    curr_assignment: Assignment,
    options: FingeringOptions,
) -> float:
    """Cost of moving from one fingered group to the next."""

    if prev_group.hand != curr_group.hand:
        return 0.0

    prev_notes = sorted(prev_group.notes, key=lambda n: (n.midi, n.source_order))
    curr_notes = sorted(curr_group.notes, key=lambda n: (n.midi, n.source_order))

    prev_center_pitch = sum(n.midi for n in prev_notes) / len(prev_notes)
    curr_center_pitch = sum(n.midi for n in curr_notes) / len(curr_notes)
    pitch_delta = curr_center_pitch - prev_center_pitch

    prev_center_axis = sum(finger_axis(prev_assignment[n.id], prev_group.hand) for n in prev_notes) / len(
        prev_notes
    )
    curr_center_axis = sum(finger_axis(curr_assignment[n.id], curr_group.hand) for n in curr_notes) / len(
        curr_notes
    )
    axis_delta = curr_center_axis - prev_center_axis
    ideal_pitch_delta = axis_delta * 2.3

    cost = abs(pitch_delta - ideal_pitch_delta) * 0.65
    cost += abs(pitch_delta) * 0.05

    # Single-note melodic movement gets more detailed penalties.
    if len(prev_notes) == 1 and len(curr_notes) == 1:
        p = prev_notes[0]
        c = curr_notes[0]
        pf = prev_assignment[p.id]
        cf = curr_assignment[c.id]
        raw_delta = c.midi - p.midi
        raw_axis = finger_axis(cf, curr_group.hand) - finger_axis(pf, prev_group.hand)

        if raw_delta != 0 and pf == cf:
            cost += options.same_finger_move_penalty * options.skill_factor
            cost += min(abs(raw_delta), 12) * 0.35

        # Fingers moving against keyboard direction usually means crossing or awkward hand rotation.
        if raw_delta * raw_axis < 0 and abs(raw_delta) > 1:
            # Thumb-under / finger-over is common in scales, so make it possible but not free.
            is_scale_cross = abs(raw_delta) <= 3 and ((pf in {3, 4} and cf == 1) or (pf == 1 and cf in {3, 4}))
            cost += (options.crossing_penalty * (0.35 if is_scale_cross else 1.0)) * options.skill_factor

        if abs(raw_delta) > options.comfortable_span_semitones:
            cost += (
                options.large_leap_penalty
                + (abs(raw_delta) - options.comfortable_span_semitones) * 1.5
            ) * options.skill_factor

        if {pf, cf} == {4, 5} and abs(raw_delta) > 2:
            cost += 2.0 * options.skill_factor

        if cf == 1 and c.is_black_key:
            cost += options.black_key_thumb_penalty * options.skill_factor

        # Small stepwise melodies should prefer neighboring fingers.
        if options.prefer_legato and abs(raw_delta) in {1, 2} and abs(raw_axis) > 2:
            cost += 1.5 * options.skill_factor

    else:
        # Chord-to-chord or chord-to-note transitions.
        if abs(pitch_delta) > options.comfortable_span_semitones:
            cost += options.large_leap_penalty * options.skill_factor
        if abs(axis_delta) < 0.2 and abs(pitch_delta) > 4:
            cost += options.same_finger_move_penalty * options.skill_factor

    return cost


def choose_fingerings_for_hand(groups: list[NoteGroup], options: FingeringOptions) -> list[Assignment]:
    """Dynamic-programming selection of global minimum-cost fingering."""

    if not groups:
        return []

    candidates = [candidate_assignments(group, options) for group in groups]
    if any(not c for c in candidates):
        raise RuntimeError("Could not generate fingering candidates for at least one note group.")

    dp: list[list[float]] = []
    back: list[list[int | None]] = []

    first_costs = [static_group_cost(groups[0], a, options) for a in candidates[0]]
    dp.append(first_costs)
    back.append([None for _ in first_costs])

    for i in range(1, len(groups)):
        layer_costs: list[float] = []
        layer_back: list[int | None] = []
        for curr_idx, curr_assignment in enumerate(candidates[i]):
            best_cost = inf
            best_prev: int | None = None
            local = static_group_cost(groups[i], curr_assignment, options)
            for prev_idx, prev_assignment in enumerate(candidates[i - 1]):
                candidate_cost = (
                    dp[i - 1][prev_idx]
                    + local
                    + transition_cost(groups[i - 1], prev_assignment, groups[i], curr_assignment, options)
                )
                if candidate_cost < best_cost:
                    best_cost = candidate_cost
                    best_prev = prev_idx
            layer_costs.append(best_cost)
            layer_back.append(best_prev)
        dp.append(layer_costs)
        back.append(layer_back)

    last_idx = min(range(len(dp[-1])), key=lambda idx: dp[-1][idx])
    path_indices = [last_idx]
    for i in range(len(groups) - 1, 0, -1):
        prev_idx = back[i][path_indices[-1]]
        if prev_idx is None:
            prev_idx = 0
        path_indices.append(prev_idx)
    path_indices.reverse()

    return [candidates[i][assignment_idx] for i, assignment_idx in enumerate(path_indices)]


def assign_fingerings(
    events: list[NoteEvent],
    options: FingeringOptions | None = None,
) -> list[NoteEvent]:
    """Assign fingering numbers in-place and return the same events list."""

    options = options or FingeringOptions()
    all_groups = group_notes(events)
    by_hand: dict[Hand, list[NoteGroup]] = {"left": [], "right": []}
    for group in all_groups:
        by_hand[group.hand].append(group)

    for hand in ("left", "right"):
        hand_groups = sorted(by_hand[hand], key=lambda g: (g.onset, g.min_midi))
        assignments = choose_fingerings_for_hand(hand_groups, options)
        for group, assignment in zip(hand_groups, assignments, strict=True):
            for note in group.notes:
                note.fingering = assignment[note.id]

    return events
