import pytest

from app.prompt import extract_prompt_section, inject_system_prompt


def test_inject_system_prompt_prepends_system_message():
    messages = [
        {"role": "user", "content": "hello"}
    ]

    result = inject_system_prompt(messages, "SYSTEM PROMPT")

    assert result[0] == {
        "role": "system",
        "content": "SYSTEM PROMPT",
    }
    assert result[1:] == messages


def test_inject_system_prompt_preserves_original_messages():
    messages = [
        {"role": "user", "content": "first"},
        {"role": "assistant", "content": "second"},
        {"role": "user", "content": "third"},
    ]

    result = inject_system_prompt(messages, "SYSTEM PROMPT")

    assert len(result) == 4
    assert result[1:] == messages


def test_inject_system_prompt_with_existing_system_message_keeps_mandatory_prompt_first():
    messages = [
        {"role": "system", "content": "UI prompt"},
        {"role": "user", "content": "hello"},
    ]

    result = inject_system_prompt(messages, "MANDATORY PROMPT")

    assert result[0]["role"] == "system"
    assert result[0]["content"] == "MANDATORY PROMPT"
    assert result[1:] == messages


def test_inject_system_prompt_rejects_non_list_messages():
    with pytest.raises(ValueError):
        inject_system_prompt("not-a-list", "SYSTEM PROMPT")


def test_extract_prompt_section_returns_only_prompt_part():
    markdown = """
# System Prompt

## Prompt

This is the actual prompt.

## Prompt Design Explanation

This is explanation for humans.
"""

    result = extract_prompt_section(markdown)

    assert "This is the actual prompt." in result
    assert "This is explanation for humans." not in result