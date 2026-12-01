# SPDX-FileCopyrightText: 2026 Christoph Martin <foss@c14n.ch>
#
# SPDX-License-Identifier: GPL-2.0-or-later


from io import StringIO
from unittest.mock import MagicMock

import pytest

from kde_builder.console.stream import Stream


class FlushedError(Exception):
    pass


def test_print_prints_if_tty() -> None:

    output = StringIO()
    output.isatty = MagicMock(return_value=True)
    output.flush = MagicMock(side_effect=FlushedError)

    assert output.isatty()

    stream = Stream(output)

    with pytest.raises(FlushedError):
        stream.print("A", end="", flush=True)
    stream.print("B", end="")

    assert "AB" == output.getvalue()


def test_print_prints_if_not_tty() -> None:

    output = StringIO()
    output.isatty = MagicMock(return_value=False)
    output.flush = MagicMock(side_effect=FlushedError)

    assert not output.isatty()

    stream = Stream(output)

    with pytest.raises(FlushedError):
        stream.print("A", end="", flush=True)
    stream.print("B", end="")

    assert "AB" == output.getvalue()


def test_print_if_tty_prints_if_tty() -> None:

    output = StringIO()
    output.isatty = MagicMock(return_value=True)
    output.flush = MagicMock(side_effect=FlushedError)

    assert output.isatty()

    stream = Stream(output)

    with pytest.raises(FlushedError):
        stream.print_if_tty("A", end="", flush=True)
    stream.print_if_tty("B", end="")

    assert "AB" == output.getvalue()


def test_print_if_tty_does_not_print_if_not_tty() -> None:

    output = StringIO()
    output.isatty = MagicMock(return_value=False)
    output.flush = MagicMock(side_effect=FlushedError)

    assert not output.isatty()

    stream = Stream(output)

    stream.print_if_tty("A", end="", flush=True)  # No print? No flush.
    stream.print_if_tty("B", end="")

    assert "" == output.getvalue()
