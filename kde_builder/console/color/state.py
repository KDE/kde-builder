# SPDX-FileCopyrightText: 2026 Christoph Martin <foss@c14n.ch>
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""Global colorization state."""

import sys

from kde_builder.console.color.env_vars import get_color_from_env_vars
from kde_builder.console.color.env_vars import set_color_env_vars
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


def set_color_enabled(value: bool, *, force: bool = False) -> None:
    """
    Enable or disable color.

    This may set environment variables. The usual memory safety concerns
    regarding setting environment variables on certain platforms apply, in
    particular in multi-threaded contexts.

    Args:
        value:
            The new setting value.
        force:
            Whether to force the setting.

            If force is True, the new value is always set.

            If force is False, the new value is only applied if the setting was
            not forced previously.
    """
    if _color_enabled.set_checked(value, force=force):
        # We only need to update synchronized state if the setting changes.

        set_color_env_vars(_color_enabled.value)

        legacy_colorizer.set_colorful_output(_color_enabled.value)
