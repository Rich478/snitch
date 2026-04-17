"""Cross-platform clipboard operations."""

import re

import pyperclip


def copy_raw(text: str) -> None:
    """Copy raw markdown text to clipboard."""
    pyperclip.copy(text)


def copy_stripped(text: str) -> None:
    """Copy text with markdown formatting removed."""
    cleaned = text
    # Remove headers
    cleaned = re.sub(r"^#{1,6}\s+", "", cleaned, flags=re.MULTILINE)
    # Remove bold/italic markers
    cleaned = re.sub(r"\*{1,3}(.+?)\*{1,3}", r"\1", cleaned)
    cleaned = re.sub(r"_{1,3}(.+?)_{1,3}", r"\1", cleaned)
    # Remove inline code backticks
    cleaned = re.sub(r"`(.+?)`", r"\1", cleaned)
    # Remove link syntax, keep text
    cleaned = re.sub(r"\[(.+?)\]\(.+?\)", r"\1", cleaned)
    # Remove horizontal rules
    cleaned = re.sub(r"^[-*_]{3,}\s*$", "", cleaned, flags=re.MULTILINE)
    # Remove image syntax
    cleaned = re.sub(r"!\[.*?\]\(.+?\)", "", cleaned)
    # Clean up table formatting: remove pipes and alignment dashes
    cleaned = re.sub(r"^\|?[-:]+\|[-:| ]+\|?\s*$", "", cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r"\|", "  ", cleaned)
    # Collapse multiple blank lines
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)

    pyperclip.copy(cleaned.strip())
