"""PDF in, checked result out. The web app and the evaluation both use this file."""

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path

from . import baseline, llm
from .pdf_text import Document
from .schema import FIELDS, Extraction
from .verify import find_page

CACHE = Path(__file__).parent.parent / ".cache"
SAMPLE_ANSWERS = Path(__file__).parent.parent / "data" / "saved_answers"  # real AI answers for the 10 samples
METHODS = {"gemini": "AI (Gemini)", "claude": "AI (Claude)", "baseline": "Rules only (no AI)"}


@dataclass
class CheckedField:
    label: str
    value: str | None
    quote: str | None
    page: int | None

    @property
    def status(self) -> str:
        if not self.value:
            return "Not found"
        return "Verified" if self.page else "Unverified"


def available_methods() -> list[str]:
    ready = []
    if os.getenv("GEMINI_API_KEY"):
        ready.append("gemini")
    if os.getenv("ANTHROPIC_API_KEY"):
        ready.append("claude")
    return ready + ["baseline"]


def extract(document: Document, method: str) -> Extraction:
    if method == "baseline":
        return baseline.extract(document.text)
    ask, model = {"gemini": (llm.ask_gemini, llm.GEMINI_MODEL), "claude": (llm.ask_claude, llm.CLAUDE_MODEL)}[method]
    # Saved answers make repeat runs free and keep the demo working if the network drops.
    # Changing the prompt, the schema, the model or the contract makes a new key.
    key = "\0".join([model, llm.INSTRUCTIONS, str(Extraction.model_json_schema()), document.text])
    name = f"{hashlib.sha256(key.encode()).hexdigest()[:24]}.json"
    for folder in (CACHE, SAMPLE_ANSWERS):
        if (folder / name).exists():
            return Extraction.model_validate_json((folder / name).read_text(encoding="utf-8"))
    result = ask(document.text)
    CACHE.mkdir(exist_ok=True)
    (CACHE / name).write_text(result.model_dump_json(indent=2), encoding="utf-8")
    return result


def check_fields(result: Extraction, document: Document) -> dict[str, CheckedField]:
    checked = {}
    for name, label in FIELDS.items():
        field = getattr(result, name)
        checked[name] = CheckedField(label, field.value, field.quote, find_page(field.quote, document))
    return checked
