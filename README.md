# Piano Fingering Tutor

Automatic piano fingering annotation and LLM-assisted practice guidance for MIDI and MusicXML scores.

`piano-fingering-tutor` analyzes piano scores, recommends fingering using heuristic + dynamic programming methods, detects difficult passages, and optionally generates natural-language practice advice using local LLMs via Ollama.

---

## Features

- MIDI / MusicXML parsing
- Automatic left/right hand separation
- Heuristic-based piano fingering recommendation
- Dynamic programming optimization
- Difficulty analysis per measure
- Fingering annotation export (MusicXML)
- Optional PDF rendering with MuseScore
- LLM-assisted practice guidance through Ollama
- JSON analysis reports

---

## Example

Input:

```text
La-Campanella.mid
```

Output:

```text
outputs/
├── La-Campanella.fingered.musicxml
├── La-Campanella.fingering_report.json
├── La-Campanella.practice_guide.txt
└── La-Campanella.fingered.pdf
```

Difficulty analysis example:

```json
{
  "measure": 12,
  "hand": "right",
  "score": 100.0,
  "max_leap": 36,
  "awkward_moves": 8,
  "reasons": [
    "large chord shapes",
    "large leaps",
    "thumb on black keys"
  ]
}
```

Generated practice guidance example:

```text
Measures 12–16 contain large right-hand leaps and repeated weak-finger stretches.
Practice slowly with rotational wrist motion and avoid excessive thumb pressure on black keys.
```

---

## Installation

### 1. Clone repository

```bash
git clone https://github.com/YOUR_USERNAME/piano-fingering-tutor.git
cd piano-fingering-tutor
```

### 2. Install package

```bash
pip install -e .
```

On Windows, if the `pft` command is not recognized, run it directly from the user script path:

```cmd
C:\Users\YOUR_NAME\AppData\Roaming\Python\Python314\Scripts\pft.exe --help
```

Or add this folder to your PATH:

```text
C:\Users\YOUR_NAME\AppData\Roaming\Python\Python314\Scripts
```

---

## Optional Dependencies

### MuseScore for PDF export

Install MuseScore Studio from:

https://musescore.org

Typical Windows path:

```text
C:\Program Files\MuseScore 4\bin\MuseScore4.exe
```

If MuseScore is not on PATH, add it temporarily in CMD:

```cmd
set PATH=%PATH%;C:\Program Files\MuseScore 4\bin
```

Then check:

```cmd
MuseScore4.exe --version
```

### Ollama for LLM practice guidance

Install Ollama from:

https://ollama.com

Run a local model:

```bash
ollama run gemma4:e4b
```

Recommended models:

- `gemma4:e4b`
- `qwen3:8b`
- `llama3:8b`

---

## Usage

### Basic annotation

```bash
pft annotate score.mid --out-dir outputs
```

### Advanced example

```bash
pft annotate La-Campanella.mid \
  --out-dir outputs \
  --level advanced \
  --hand-size medium \
  --llm ollama:gemma4:e4b \
  --lang ko
```

Windows CMD one-line example:

```cmd
C:\Users\YOUR_NAME\AppData\Roaming\Python\Python314\Scripts\pft.exe annotate ".\La-Campanella.mid" --out-dir outputs --level advanced --hand-size medium --llm ollama:gemma4:e4b --lang ko
```

### PDF rendering

```bash
pft annotate score.musicxml \
  --out-dir outputs \
  --render-pdf
```

---

## Python API

```python
from piano_fingering_tutor import annotate_score

result = annotate_score(
    "La-Campanella.mid",
    output_dir="outputs",
    skill_level="advanced",
    hand_size="medium",
    llm_provider="ollama",
    llm_model="gemma4:e4b",
    language="ko",
)

print(result.musicxml_path)
print(result.report_path)
print(result.guide_path)
```

---

## How It Works

### Fingering engine

The fingering engine combines:

- heuristic cost functions
- dynamic programming optimization
- hand movement penalties
- awkward stretch detection
- thumb-on-black-key penalties
- repeated finger penalties

The algorithm searches for a low-cost fingering sequence across the score.

### Difficulty analysis

Difficulty scores are estimated using:

- note density
- leap distance
- chord size
- weak-finger stretches
- repeated awkward movements

### LLM-assisted practice guidance

The package can optionally send difficulty summaries to a local LLM through Ollama.

Example workflow:

```text
MIDI/MusicXML
    ↓
Fingering analysis
    ↓
Difficulty extraction
    ↓
Ollama LLM
    ↓
Natural-language practice advice
```

---

## Supported Formats

| Format | Support |
|---|---|
| MIDI (.mid) | Yes |
| MusicXML (.musicxml / .mxl) | Yes |
| PDF export | Optional |
| MuseScore integration | Optional |

---

## Known Limitations

- Fingering quality is heuristic-based and is not equivalent to professional editorial editions.
- MIDI files without hand separation may produce imperfect results.
- Very dense virtuosic passages may contain unrealistic fingerings.
- PDF rendering requires MuseScore installation.
- The first MVP does not expose a `--musescore-path` CLI option; MuseScore should be available through PATH.

---

## Roadmap

- Better thumb-under modeling
- Machine-learned fingering refinement
- Multi-version fingering suggestions
- Hand-size adaptive optimization
- MuseScore plugin integration
- Real-time MIDI feedback
- Fingering dataset benchmarking

---

## License

MIT License

---

## Citation

```bibtex
@software{piano_fingering_tutor,
  title={Piano Fingering Tutor},
  author={Ban, Byunghyun},
  year={2026},
  url={https://github.com/YOUR_USERNAME/piano-fingering-tutor}
}
```
