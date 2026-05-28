from pathlib import Path
from typing import Any


DEFAULT_SYSTEM_PROMPT = """
You are a structured data extraction assistant.
Always return valid JSON in the required schema.
Do not invent missing information.
Use null for unknown values.
Include confidence scores for uncertain fields.
""".strip()


def extract_prompt_section(markdown_content: str) -> str:
    start_marker = "## Prompt"
    end_marker = "## Prompt Design Explanation"

    if start_marker not in markdown_content:
        return markdown_content.strip()

    prompt_part = markdown_content.split(start_marker, maxsplit=1)[1]

    if end_marker in prompt_part:
        prompt_part = prompt_part.split(end_marker, maxsplit=1)[0]

    return prompt_part.strip()


def load_system_prompt() -> str:
    possible_paths = [
        Path(__file__).resolve().parents[2] / "SYSTEM_PROMPT.md",
        Path(__file__).resolve().parents[3] / "SYSTEM_PROMPT.md",
    ]

    for prompt_path in possible_paths:
        if prompt_path.exists():
            content = prompt_path.read_text(encoding="utf-8").strip()
            if content:
                return extract_prompt_section(content)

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