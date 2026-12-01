# SPDX-FileCopyrightText: 2026 Christoph Martin <foss@c14n.ch>
#
# SPDX-License-Identifier: GPL-2.0-or-later

import sys

from kde_builder.console.color.legacy import LegacyColorizer
from kde_builder.console.color.stream import ColorStream

_stdout_legacy_colorizer = LegacyColorizer()
stdout = ColorStream(
    sys.stdout,
    legacy_colorizer=_stdout_legacy_colorizer,
)

_stderr_legacy_colorizer = LegacyColorizer()
stderr = ColorStream(
    sys.stderr,
    legacy_colorizer=_stderr_legacy_colorizer,
)
