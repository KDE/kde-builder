# SPDX-FileCopyrightText: 2026 Christoph Martin <foss@c14n.ch>
#
# SPDX-License-Identifier: GPL-2.0-or-later

import os
from collections.abc import Mapping
from collections.abc import MutableMapping


def get_color_from_env_vars[T](
    default: T,
    *,
    environment: Mapping[str, str] | None = None,
) -> bool | T:
    """
    Determine whether color should be enabled.

    Broadly replicates Python's approach to controlling color. It performs the
    following checks in order:

    If the `PYTHON_COLORS` environment variable is set, then we enable color
    if its value is equal to `1`, and disable color if it is set to `0`.

    If the `NO_COLOR` environment variable is present, color is disabled.

    If the `FORCE_COLOR` environment variable is present, color is enabled.

    If the `TERM` environment variable is set to `dumb`, color is disabled.

    Finally, if neither of the above applies, return `default`.
    """
    if environment is None:
        environment = os.environ

    # See https://docs.python.org/3/using/cmdline.html#envvar-PYTHON_COLORS
    python_colors = environment.get("PYTHON_COLORS")
    if python_colors == "1":
        return True
    elif python_colors == "0":
        return False

    # See https://no-color.org/
    if environment.get("NO_COLOR", "") != "":
        return False

    # See https://force-color.org/
    if environment.get("FORCE_COLOR", "") != "":
        return True

    # See https://docs.python.org/3/using/cmdline.html#using-on-controlling-color
    if environment.get("TERM", "") == "dumb":
        return False

    return default


def set_color_env_vars(
    value: bool,
    *,
    environment: MutableMapping[str, str] | None = None,
) -> None:
    """
    Set environment variables that control color.

    The usual memory safety concerns regarding setting environment variables on
    certain platforms apply, in particular in multi-threaded contexts.
    """
    if environment is None:
        environment = os.environ

    if value:
        environment.pop("NO_COLOR", None)
        environment["FORCE_COLOR"] = "1"
    else:
        environment["NO_COLOR"] = "1"

    # Don't let python do its own thing.
    environment.pop("PYTHON_COLORS", None)
