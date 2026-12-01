# SPDX-FileCopyrightText: 2026 Christoph Martin <foss@c14n.ch>
#
# SPDX-License-Identifier: GPL-2.0-or-later

import sys

from kde_builder.console.color.env_vars import set_color_env_vars
from kde_builder.console.color.legacy import LegacyColorizer
from kde_builder.console.color.settings import ColorSettings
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


def apply_color_settings_globally(color_settings: ColorSettings) -> None:
    """
    Apply ColorSettings globally.

    This may set environment variables. The usual memory safety concerns
    regarding setting environment variables on certain platforms apply, in
    particular in multi-threaded contexts.
    """
    configured = color_settings.get_or_default(None)
    if configured is not None:
        set_color_env_vars(configured)

    _stderr_legacy_colorizer.set_colorful_output(color_settings.enabled_on(stderr.output))
    _stdout_legacy_colorizer.set_colorful_output(color_settings.enabled_on(stdout.output))
