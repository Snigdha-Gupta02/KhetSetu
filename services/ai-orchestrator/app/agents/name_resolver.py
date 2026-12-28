"""Matches a name the person typed to one stored record."""

from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

OPTION_SEPARATOR = ", "


class NeedsAnswer(Exception):  # noqa: N818
    """The conversation needs one more answer before it can go on."""

    def __init__(self, key: str, values: dict[str, str]) -> None:
        """Keep the message key and the values that fill it."""
        super().__init__(key)
        self.key = key
        self.values = values


def pick_by_name(kind: str, name: str, candidates: Sequence[tuple[UUID, str]]) -> UUID:
    """Return the id of the one candidate that matches the name.

    An exact match (ignoring case) wins; otherwise a name that contains the typed
    text counts.

    Raises:
        NeedsAnswer: If no candidate matches, or more than one does.

    """
    wanted = name.strip().casefold()
    exact = [item for item in candidates if item[1].casefold() == wanted]
    matches = exact or [item for item in candidates if wanted in item[1].casefold()]
    if len(matches) == 1:
        return matches[0][0]
    if not matches:
        raise NeedsAnswer("ask_unknown", {"kind": kind, "name": name})
    options = OPTION_SEPARATOR.join(item[1] for item in matches)
    raise NeedsAnswer("ask_ambiguous", {"kind": kind, "name": name, "options": options})
