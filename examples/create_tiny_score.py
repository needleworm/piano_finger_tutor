"""Create a tiny MusicXML score for trying the package.

Run:
    python examples/create_tiny_score.py
    pft annotate examples/tiny_scale.musicxml --out-dir outputs --llm ollama:qwen3:8b
"""

from pathlib import Path

from music21 import meter, note, stream

out = Path(__file__).with_name("tiny_scale.musicxml")

score = stream.Score()
right = stream.Part(id="RH")
right.insert(0, meter.TimeSignature("4/4"))
for name in ["C4", "D4", "E4", "F4", "G4", "A4", "B4", "C5"]:
    n = note.Note(name, quarterLength=0.5)
    right.append(n)
score.insert(0, right)
score.write("musicxml", fp=str(out))
print(out)
