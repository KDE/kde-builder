# SPDX-FileCopyrightText: 2026 Christoph Martin <foss@c14n.ch>
#
# SPDX-License-Identifier: GPL-2.0-or-later

import builtins

from kde_builder.console.protocols import OutputProtocol


class Stream:
    """A wrapper for an output stream (e.g. stdout or stderr)."""

    def __init__(self, output: OutputProtocol) -> None:
        self._output = output
        self._is_tty = output.isatty()

    @property
    def is_tty(self) -> bool:
        return self._is_tty

    @property
    def output(self) -> OutputProtocol:
        return self._output

    def flush(self) -> None:
        self._output.flush()

    def print(
        self,
        *args: object,
        sep: str | None = " ",
        end: str | None = "\n",
        flush: bool = False,
    ) -> None:
        """Print to the registered output."""
        builtins.print(*args, sep=sep, end=end, file=self._output, flush=flush)

    def print_if_tty(
        self,
        *args: object,
        sep: str | None = " ",
        end: str | None = "\n",
        flush: bool = False,
    ) -> None:
        """Print to the registered output, if it is a TTY."""
        if self._is_tty:
            self.print(*args, sep=sep, end=end, flush=flush)
