# SPDX-FileCopyrightText: 2026 Christoph Martin <foss@c14n.ch>
#
# SPDX-License-Identifier: GPL-2.0-or-later


import sys
from unittest.mock import Mock

import pytest

from kde_builder.console.color.stream import ColorStream
from kde_builder.console.protocols import ColorizerProtocol
from kde_builder.console.protocols import OutputProtocol


def test_protocol_matches_stdout(capsys: pytest.CaptureFixture[str]):
    with capsys.disabled():
        assert isinstance(sys.stdout, OutputProtocol)


def test_protocol_matches_stderr(capsys: pytest.CaptureFixture[str]):
    with capsys.disabled():
        assert isinstance(sys.stderr, OutputProtocol)


def test_protocol_matches_color_stream():
    color_stream = ColorStream(sys.stdout, legacy_colorizer=Mock())
    assert isinstance(color_stream, ColorizerProtocol)
