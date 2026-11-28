import sys
from collections.abc import Mapping
from re import split as re_split
from typing import Any

from yarl import URL


def debugger_is_active() -> bool:
    """Return if the debugger is currently active"""
    return hasattr(sys, "gettrace") and sys.gettrace() is not None


def is_digit(value: str) -> bool:
    """Return if the value contains all digits from 0-9"""
    return all((v in "0123456789") for v in value) if value else False


def is_numeric(value: str) -> bool:
    """Return if the value contains positive numeric string"""
    return all((v in "0123456789.") for v in value) if value else False


def clean_string(value: str) -> str:
    """Return a clean printable string"""
    return "".join(c if c.isprintable() else " " for c in value).strip()


def clean_alt_titles(alt_title: str | None) -> list[str]:
    if alt_title is None:
        return []
    else:
        result = []

        for x in re_split(r"[/\\\r\n]+", alt_title):
            x = clean_string(x)
            if len(x) > 0:
                result.append(x)

        return result


def clean_chapter_title(chapter: float, title: str | None = None) -> str:
    if title is None or title == "" or title == str(chapter):
        return f"Chapter {chapter:.1f}".removesuffix(".0")
    else:
        return title


def normalize_url(url: str | URL, base_url: str | URL) -> str:
    url = URL(url)
    base_url = URL(base_url)

    if url.is_absolute():
        return str(url)
    else:
        return str(base_url.join(url))


def dict_get_recursive(
    obj: Mapping[str, Any], *keys: str, default: Any = None
) -> Any:
    if not isinstance(obj, Mapping):
        return default

    try:
        result = obj

        for key in keys:
            result = result[key]

        return result
    except KeyError:
        return default
