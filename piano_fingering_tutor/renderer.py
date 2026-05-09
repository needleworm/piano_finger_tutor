from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


class RenderError(RuntimeError):
    pass


def render_pdf_with_musescore(
    musicxml_path: str | Path,
    output_pdf: str | Path,
    musescore_bin: str | None = None,
) -> Path:
    """Render MusicXML to PDF using MuseScore if available.

    This package intentionally does not vendor a renderer. Install MuseScore and
    pass ``--render-pdf`` to the CLI, or use the annotated MusicXML directly.
    """

    source = Path(musicxml_path)
    target = Path(output_pdf)
    target.parent.mkdir(parents=True, exist_ok=True)

    executable = _find_musescore(musescore_bin)
    if executable is None:
        raise RenderError(
            "MuseScore executable not found. Install MuseScore or pass --musescore-bin. "
            "The annotated MusicXML output was still generated."
        )

    commands = [
        [executable, "-o", str(target), str(source)],
        [executable, str(source), "-o", str(target)],
    ]
    last_error: str | None = None
    for cmd in commands:
        completed = subprocess.run(cmd, check=False, capture_output=True, text=True)
        if completed.returncode == 0 and target.exists():
            return target
        last_error = (completed.stderr or completed.stdout or "").strip()

    raise RenderError(f"MuseScore failed to render PDF. Last error: {last_error}")


def _find_musescore(preferred: str | None = None) -> str | None:
    if preferred:
        found = shutil.which(preferred)
        if found:
            return found
        preferred_path = Path(preferred)
        if preferred_path.exists():
            return str(preferred_path)
        return None

    for name in ("musescore", "mscore", "mscore4", "MuseScore4", "MuseScore"):
        found = shutil.which(name)
        if found:
            return found
    return None
