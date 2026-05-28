from pathlib import Path
from typing import Any


DEFAULT_SYSTEM_PROMPT = """
You are a structured data extraction assistant.
Always return valid JSON in the required schema.
Do not invent missing information.
Use null for unknown values.
Include confidence scores for uncertain fields.
""".strip()


def load_system_prompt() -> str:
    prompt_path = Path(__file__).resolve().parents[2] / "SYSTEM_PROMPT.md"

    if prompt_path.exists():
        content = prompt_path.read_text(encoding="utf-8").strip()
        if content:
            return content

    return DEFAULT_SYSTEM_PROMPT


def inject_system_prompt(
    messages: list[dict[str, Any]],
    system_prompt: str,
) -> list[dict[str, Any]]:
    if not isinstance(messages, list):
        raise ValueError("messages must be a list")

    return [
        {
            "role": "system",
            "content": system_prompt,
        },
        *messages,
    ]