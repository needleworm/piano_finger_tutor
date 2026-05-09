from piano_fingering_tutor.fingering import assign_fingerings, candidate_assignments, finger_axis
from piano_fingering_tutor.models import FingeringOptions, NoteEvent, NoteGroup


def make_note(i: int, midi: int, onset: float, hand: str = "right") -> NoteEvent:
    return NoteEvent(
        id=f"n{i}",
        onset=onset,
        duration=1.0,
        midi=midi,
        pitch_name=str(midi),
        measure=1,
        hand=hand,
        source_order=i,
    )


def test_finger_axis_left_right():
    assert finger_axis(1, "right") == 1
    assert finger_axis(5, "right") == 5
    assert finger_axis(5, "left") == 1
    assert finger_axis(1, "left") == 5


def test_candidate_assignments_for_right_chord_are_ordered():
    notes = [make_note(0, 60, 0), make_note(1, 64, 0), make_note(2, 67, 0)]
    group = NoteGroup(onset=0, hand="right", notes=notes)
    candidates = candidate_assignments(group, FingeringOptions())
    assert candidates
    first = candidates[0]
    assert first["n0"] < first["n1"] < first["n2"]


def test_assign_fingerings_scale_has_all_fingers():
    notes = [make_note(i, midi, i * 0.5) for i, midi in enumerate([60, 62, 64, 65, 67])]
    assign_fingerings(notes, FingeringOptions(skill_level="beginner"))
    assert all(n.fingering is not None for n in notes)
    assert all(1 <= n.fingering <= 5 for n in notes if n.fingering is not None)
