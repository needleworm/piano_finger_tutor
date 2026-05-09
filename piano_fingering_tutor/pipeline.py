from __future__ import annotations

from pathlib import Path

from .annotator import annotate_musicxml
from .difficulty import analyze_difficulty, top_difficult_measures
from .fingering import assign_fingerings
from .hand_splitter import SplitStrategy, split_hands
from .llm.ollama import OllamaError, generate_ollama_guide
from .models import FingeringOptions, HandSize, PipelineResult, SkillLevel
from .parser import parse_score
from .renderer import RenderError, render_pdf_with_musescore
from .report import build_report_dict, compact_report_for_llm, write_json_report


def annotate_score(
    input_path: str | Path,
    *,
    output_dir: str | Path = ".",
    output_musicxml: str | Path | None = None,
    output_report: str | Path | None = None,
    output_guide: str | Path | None = None,
    output_pdf: str | Path | None = None,
    skill_level: SkillLevel = "beginner",
    hand_size: HandSize = "medium",
    split_strategy: SplitStrategy = "auto",
    middle_c: int = 60,
    llm_provider: str | None = None,
    llm_model: str = "qwen3:8b",
    ollama_url: str = "http://localhost:11434",
    language: str = "ko",
    render_pdf: bool = False,
    musescore_bin: str | None = None,
    add_lyrics_fallback: bool = True,
) -> PipelineResult:
    """Run the complete fingering annotation pipeline.

    Parameters
    ----------
    input_path:
        MIDI, MusicXML, or another score format supported by music21.
    llm_provider:
        Currently supports ``None`` or ``"ollama"``. Fingering itself is always
        deterministic heuristic/DP; the LLM only writes the practice guide.
    render_pdf:
        If true, tries to render the annotated MusicXML via MuseScore.
    """

    source = Path(input_path)
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = source.stem

    musicxml_path = Path(output_musicxml) if output_musicxml else out_dir / f"{stem}.fingered.musicxml"
    report_path = Path(output_report) if output_report else out_dir / f"{stem}.fingering_report.json"
    guide_path = Path(output_guide) if output_guide else out_dir / f"{stem}.practice_guide.txt"
    pdf_path = Path(output_pdf) if output_pdf else out_dir / f"{stem}.fingered.pdf"

    options = FingeringOptions(skill_level=skill_level, hand_size=hand_size)

    events = parse_score(source)
    split_hands(events, strategy=split_strategy, middle_c=middle_c)
    assign_fingerings(events, options=options)
    difficulties = analyze_difficulty(events)
    difficult_measures = top_difficult_measures(difficulties)

    annotate_musicxml(
        source,
        events,
        musicxml_path,
        add_lyrics_fallback=add_lyrics_fallback,
    )

    report = build_report_dict(events, difficulties, options, input_path=str(source))
    write_json_report(report, report_path)

    guide_output: str | None = None
    if llm_provider:
        provider = llm_provider.lower().strip()
        if provider != "ollama":
            raise ValueError("Only llm_provider='ollama' is currently supported in this MVP.")
        try:
            guide_text = generate_ollama_guide(
                compact_report_for_llm(report),
                model=llm_model,
                base_url=ollama_url,
                language=language,
            )
        except OllamaError as exc:
            guide_text = (
                "[Ollama guide generation failed]\n"
                f"{exc}\n\n"
                "The fingering MusicXML and JSON report were generated successfully."
            )
        guide_path.parent.mkdir(parents=True, exist_ok=True)
        guide_path.write_text(guide_text + "\n", encoding="utf-8")
        guide_output = str(guide_path)

    pdf_output: str | None = None
    if render_pdf:
        try:
            rendered = render_pdf_with_musescore(musicxml_path, pdf_path, musescore_bin=musescore_bin)
            pdf_output = str(rendered)
        except RenderError as exc:
            # Do not fail the whole pipeline when only rendering is unavailable.
            render_note = out_dir / f"{stem}.render_error.txt"
            render_note.write_text(str(exc) + "\n", encoding="utf-8")

    return PipelineResult(
        input_path=str(source),
        musicxml_path=str(musicxml_path),
        report_path=str(report_path),
        guide_path=guide_output,
        pdf_path=pdf_output,
        note_count=len(events),
        difficult_measures=difficult_measures,
    )
