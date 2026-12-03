"""Model providers. Each provider takes a prompt and returns the model's text answer."""

import json
import os
from pathlib import Path

import requests

SYSTEM_HINT = (
    "Answer with one Python code block containing the requested function, "
    "followed by a short explanation of your approach."
)


class Provider:
    name = "base"

    def generate(self, task_id: str, prompt: str) -> str:
        raise NotImplementedError


class GeminiProvider(Provider):
    """Google Gemini via REST. Needs GEMINI_API_KEY."""

    def __init__(self, model: str = "gemini-2.0-flash"):
        self.model = model
        self.name = f"gemini:{model}"
        self.key = os.environ.get("GEMINI_API_KEY")
        if not self.key:
            raise RuntimeError("Set GEMINI_API_KEY to use the Gemini provider.")

    def generate(self, task_id: str, prompt: str) -> str:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        body = {"contents": [{"parts": [{"text": f"{SYSTEM_HINT}\n\n{prompt}"}]}]}
        r = requests.post(url, params={"key": self.key}, json=body, timeout=60)
        r.raise_for_status()
        return r.json()["candidates"][0]["content"]["parts"][0]["text"]


class OllamaProvider(Provider):
    """Local model through Ollama (http://localhost:11434)."""

    def __init__(self, model: str = "qwen2.5:3b", host: str | None = None):
        self.model = model
        self.name = f"ollama:{model}"
        self.host = host or os.environ.get("OLLAMA_HOST", "http://localhost:11434")

    def generate(self, task_id: str, prompt: str) -> str:
        r = requests.post(
            f"{self.host}/api/generate",
            json={"model": self.model, "prompt": f"{SYSTEM_HINT}\n\n{prompt}", "stream": False},
            timeout=300,
        )
        r.raise_for_status()
        return r.json()["response"]


class ReplayProvider(Provider):
    """Reads saved answers from a JSON file ({task_id: answer}). Runs offline, no API key."""

    def __init__(self, path: str):
        self.path = Path(path)
        self.name = f"replay:{self.path.stem}"
        self.answers = json.loads(self.path.read_text(encoding="utf-8"))

    def generate(self, task_id: str, prompt: str) -> str:
        return self.answers.get(task_id, "")


def make_provider(spec: str) -> Provider:
    """Build a provider from a spec like 'gemini', 'gemini:gemini-2.0-flash', 'ollama:qwen2.5:3b' or 'replay:path.json'."""
    kind, _, arg = spec.partition(":")
    if kind == "gemini":
        return GeminiProvider(arg or "gemini-2.0-flash")
    if kind == "ollama":
        return OllamaProvider(arg or "qwen2.5:3b")
    if kind == "replay":
        return ReplayProvider(arg)
    raise ValueError(f"Unknown provider '{spec}'. Use gemini, ollama or replay:<file>.")
