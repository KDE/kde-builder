# SPDX-FileCopyrightText: 2026 Christoph Martin <foss@c14n.ch>
#
# SPDX-License-Identifier: GPL-2.0-or-later

import io
from unittest.mock import MagicMock

from kde_builder.console.color.legacy import LegacyColorizer
from kde_builder.console.color.stream import ColorStream


def test_color_stream_colorizes() -> None:

    legacy_colorizer = LegacyColorizer()
    legacy_colorizer.set_colorful_output(True)

    output = io.StringIO()
    output.isatty = MagicMock(return_value=True)

    assert output.isatty(), "Sanity Check: Used correct kwarg for MagicMock()"

    color_stream = ColorStream(
        output,
        legacy_colorizer=legacy_colorizer,
    )
    color_stream.print("r[RED]", colorize=True)
    color_stream.print_if_tty("g[GREEN]", colorize=True)

    assert "\033[31mRED" in output.getvalue()
    assert "\033[32mGREEN" in output.getvalue()
