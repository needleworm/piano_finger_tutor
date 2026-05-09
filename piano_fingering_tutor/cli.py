from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from . import __version__
from .pipeline import annotate_score


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pft",
        description="Automatic piano fingering annotation + optional Ollama practice guide.",
    )
    parser.add_argument("--version", action="version", version=f"piano-fingering-tutor {__version__}")

    sub = parser.add_subparsers(dest="command", required=True)
    annotate = sub.add_parser("annotate", help="Annotate a MIDI/MusicXML score with finger numbers.")
    annotate.add_argument("input", help="Input .mid/.midi/.musicxml/.xml/.mxl score")
    annotate.add_argument("--out-dir", default="outputs", help="Output directory")
    annotate.add_argument("--out-musicxml", default=None, help="Explicit annotated MusicXML path")
    annotate.add_argument("--out-report", default=None, help="Explicit JSON report path")
    annotate.add_argument("--out-guide", default=None, help="Explicit LLM guide text path")
    annotate.add_argument("--out-pdf", default=None, help="Explicit PDF path when --render-pdf is used")
    annotate.add_argument(
        "--level",
        choices=["beginner", "intermediate", "advanced"],
        default="beginner",
        help="Student skill level used by fingering heuristics",
    )
    annotate.add_argument(
        "--hand-size",
        choices=["small", "medium", "large"],
        default="medium",
        help="Approximate hand span used by fingering heuristics",
    )
    annotate.add_argument(
        "--split-strategy",
        choices=["auto", "staff", "pitch"],
        default="auto",
        help="Hand splitting strategy",
    )
    annotate.add_argument("--middle-c", type=int, default=60, help="Pitch threshold for hand splitting")
    annotate.add_argument(
        "--llm",
        default=None,
        help="Optional LLM guide provider. Example: ollama:qwen3:8b or ollama:llama3.1",
    )
    annotate.add_argument("--ollama-url", default="http://localhost:11434", help="Ollama base URL")
    annotate.add_argument("--lang", default="ko", help="Guide language, e.g. ko or en")
    annotate.add_argument("--render-pdf", action="store_true", help="Render PDF via MuseScore")
    annotate.add_argument("--musescore-bin", default=None, help="MuseScore executable path/name")
    annotate.add_argument(
        "--no-lyrics-fallback",
        action="store_true",
        help="Do not add lyric fallback labels in MusicXML",
    )

    return parser


def parse_llm_spec(spec: str | None) -> tuple[str | None, str]:
    if not spec:
        return None, "qwen3:8b"
    if ":" not in spec:
        return spec, "qwen3:8b"
    provider, model = spec.split(":", 1)
    return provider, model


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "annotate":
        provider, model = parse_llm_spec(args.llm)
        result = annotate_score(
            args.input,
            output_dir=args.out_dir,
            output_musicxml=args.out_musicxml,
            output_report=args.out_report,
            output_guide=args.out_guide,
            output_pdf=args.out_pdf,
            skill_level=args.level,
            hand_size=args.hand_size,
            split_strategy=args.split_strategy,
            middle_c=args.middle_c,
            llm_provider=provider,
            llm_model=model,
            ollama_url=args.ollama_url,
            language=args.lang,
            render_pdf=args.render_pdf,
            musescore_bin=args.musescore_bin,
            add_lyrics_fallback=not args.no_lyrics_fallback,
        )
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
