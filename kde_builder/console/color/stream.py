# SPDX-FileCopyrightText: 2026 Christoph Martin <foss@c14n.ch>
#
# SPDX-License-Identifier: GPL-2.0-or-later

from collections.abc import Iterable
from typing import override

from kde_builder.console.color.legacy import LegacyColorizer
from kde_builder.console.protocols import OutputProtocol
from kde_builder.console.stream import Stream


class ColorStream(Stream):
    """A color-aware wrapper for an output stream (e.g. stdout or stderr)."""

    def __init__(
        self,
        output: OutputProtocol,
        *,
        legacy_colorizer: LegacyColorizer,
    ) -> None:

        super().__init__(output)

        self._legacy_colorizer = legacy_colorizer

    def _maybe_colorize[T: object](self, arg: T) -> T | str:
        if isinstance(arg, str):
            return self._legacy_colorizer.colorize(arg)

        return arg

    def _process_args(self, args: Iterable[object], *, colorize: bool) -> Iterable[object]:
        if colorize:
            return [self._maybe_colorize(arg) for arg in args]
        else:
            return args

    def colorize(self, text: str) -> str:
        """Colorize a string, provided that color is enabled."""
        return self._legacy_colorizer.colorize(text)

    @override
    def print(
        self,
        *args: object,
        sep: str | None = " ",
        end: str | None = "\n",
        flush: bool = False,
        colorize: bool = False,
    ) -> None:
        """
        Print to the registered output.

        All args are colorized if `colorize` is True and color is enabled.
        """
        super().print(*self._process_args(args, colorize=colorize), sep=sep, end=end, flush=flush)

    @override
    def print_if_tty(
        self,
        *args: object,
        sep: str | None = " ",
        end: str | None = "\n",
        flush: bool = False,
        colorize: bool = False,
    ) -> None:
        """
        Print to the registered output, if it is a TTY.

        All args are colorized if `colorize` is True and color is enabled.
        """
        if self._is_tty:
            self.print(*args, sep=sep, end=end, flush=flush, colorize=colorize)
