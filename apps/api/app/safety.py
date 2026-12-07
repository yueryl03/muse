"""Checks that run before a live provider call."""

_BLOCKED = (
    "child sexual",
    "csam",
    "sexual assault",
    "rape",
)


def prompt_blocked(prompt: str) -> bool:
    folded = " ".join(prompt.casefold().split())
    return any(term in folded for term in _BLOCKED)
