# SPDX-FileCopyrightText: 2026 Christoph Martin <foss@c14n.ch>
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""Global colorization state."""

import sys

from kde_builder.console.color.env_vars import get_color_from_env_vars
from kde_builder.console.color.legacy import LegacyColorizer
from kde_builder.util.forceable import ForceableBool

# This is the root cause for issue #253, but made visible explicitly.
#
# See https://invent.kde.org/sdk/kde-builder/-/work_items/253
_color_enabled = ForceableBool("color_enabled", get_color_from_env_vars(sys.stdout.isatty()))


legacy_colorizer = LegacyColorizer()
legacy_colorizer.set_colorful_output(_color_enabled.value)


def colorize(text: str) -> str:
    """Colorize a string, provided that color is enabled."""
    return legacy_colorizer.colorize(text)
