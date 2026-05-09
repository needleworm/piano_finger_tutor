from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import FingeringOptions, MeasureDifficulty, NoteEvent


def build_report_dict(
    events: list[NoteEvent],
    difficulties: list[MeasureDifficulty],
    options: FingeringOptions,
    input_path: str,
) -> dict[str, Any]:
    top = sorted(difficulties, key=lambda d: d.score, reverse=True)[:10]
    return {
        "schema_version": "0.1",
        "input_path": input_path,
        "options": options.to_dict(),
        "summary": {
            "note_count": len(events),
            "measure_count": len({e.measure for e in events}),
            "right_hand_notes": sum(1 for e in events if e.hand == "right"),
            "left_hand_notes": sum(1 for e in events if e.hand == "left"),
        },
        "top_difficult_measures": [d.to_dict() for d in top],
        "measure_difficulty": [d.to_dict() for d in difficulties],
        "notes": [e.to_dict() for e in sorted(events, key=lambda n: n.source_order)],
    }


def write_json_report(report: dict[str, Any], output_path: str | Path) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def compact_report_for_llm(report: dict[str, Any], limit: int = 8) -> dict[str, Any]:
    """Trim full report to the facts a local LLM needs for practice guidance."""

    top = report.get("top_difficult_measures", [])[:limit]
    notes = report.get("notes", [])
    selected_measures = {m["measure"] for m in top if "measure" in m}
    selected_notes = [
        {
            "measure": n["measure"],
            "hand": n["hand"],
            "pitch": n["pitch_name"],
            "onset": n["onset"],
            "duration": n["duration"],
            "fingering": n["fingering"],
        }
        for n in notes
        if n.get("measure") in selected_measures
    ]
    return {
        "summary": report.get("summary", {}),
        "options": report.get("options", {}),
        "top_difficult_measures": top,
        "selected_notes": selected_notes[:220],
    }
