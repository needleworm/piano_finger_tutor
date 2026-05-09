from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import requests

from .prompts import build_practice_prompt


class OllamaError(RuntimeError):
    pass


@dataclass(slots=True)
class OllamaClient:
    model: str = "qwen3:8b"
    base_url: str = "http://localhost:11434"
    timeout: float = 120.0

    def generate(self, prompt: str) -> str:
        url = self.base_url.rstrip("/") + "/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.2,
            },
        }
        try:
            response = requests.post(url, json=payload, timeout=self.timeout)
        except requests.RequestException as exc:
            raise OllamaError(
                f"Could not connect to Ollama at {self.base_url}. "
                "Start Ollama and run: ollama pull <model>"
            ) from exc

        if response.status_code >= 400:
            raise OllamaError(f"Ollama returned HTTP {response.status_code}: {response.text[:500]}")

        try:
            data: dict[str, Any] = response.json()
        except ValueError as exc:
            raise OllamaError("Ollama response was not valid JSON.") from exc

        text = data.get("response")
        if not isinstance(text, str):
            raise OllamaError("Ollama response did not contain a text field named 'response'.")
        return text.strip()


def generate_ollama_guide(
    compact_report: dict[str, Any],
    *,
    model: str = "qwen3:8b",
    base_url: str = "http://localhost:11434",
    language: str = "ko",
    timeout: float = 120.0,
) -> str:
    prompt = build_practice_prompt(compact_report, language=language)
    client = OllamaClient(model=model, base_url=base_url, timeout=timeout)
    return client.generate(prompt)
