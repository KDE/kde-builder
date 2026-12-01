# SPDX-FileCopyrightText: 2026 Christoph Martin <foss@c14n.ch>
#
# SPDX-License-Identifier: GPL-2.0-or-later

from typing import Protocol
from typing import runtime_checkable


@runtime_checkable
class ColorizerProtocol(Protocol):
    """Conditionally colorize text."""

    def colorize(self, text: str) -> str:
        """Colorize text, if color is enabled."""


@runtime_checkable
class OutputProtocol(Protocol):
    """Set of methods required for output streams."""

    def isatty(self) -> bool:
        pass

    def write(self, s: str, /) -> int:
        pass

    def flush(self) -> None:
        pass
