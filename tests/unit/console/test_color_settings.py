# SPDX-FileCopyrightText: 2026 Christoph Martin <foss@c14n.ch>
#
# SPDX-License-Identifier: GPL-2.0-or-later

from collections.abc import Mapping
from unittest.mock import MagicMock
from unittest.mock import Mock

import pytest

from kde_builder.console.color.settings import ColorSettings
from kde_builder.console.protocols import OutputProtocol

is_tty = Mock()
is_tty.isatty = MagicMock(return_value=True)


no_tty = Mock()
no_tty.isatty = MagicMock(return_value=False)


def test_sanity_checks():
    # It's easy to get **kwargs of MagicMock() wrong.
    assert is_tty.isatty()
    assert not no_tty.isatty()


def parametrize_output(fn):
    return pytest.mark.parametrize(
        argnames="output",
        argvalues=[
            pytest.param(is_tty, id="TTY"),
            pytest.param(no_tty, id="NOTTY"),
        ],
    )(fn)


def parametrize_true_false_none(name: str):
    return pytest.mark.parametrize(
        argnames=name,
        argvalues=[
            pytest.param(x, id=f"{name}={x}")
            for x in [
                True,
                False,
                None,
            ]
        ],
    )


@parametrize_true_false_none("from_file")
@parametrize_true_false_none("from_env_vars")
@parametrize_output
@pytest.mark.parametrize(
    argnames="arg,expected",
    argvalues=[
        pytest.param(*x, id=x[0])
        for x in [
            ("--color", True),
            ("--no-color", False),
            # Soft Deprecated:
            ("--colorful-output", True),
            ("--no-colorful-output", False),
        ]
    ],
)
def test_color_settings_cascade(
    from_env_vars: bool | None,
    from_file: bool | None,
    output: OutputProtocol,
    arg: str,
    expected: bool,
) -> None:

    color_settings = ColorSettings(from_env_vars=from_env_vars)

    # Environment variables trump output.isatty()
    if from_env_vars is not None:
        assert from_env_vars == color_settings.enabled_on(output)
    else:
        assert output.isatty() == color_settings.enabled_on(output)

    # Config file trumps both environment variables and output.isatty()
    if from_file is not None:
        color_settings.set_from_file(from_file)
        assert from_file == color_settings.enabled_on(output)
    elif from_env_vars is not None:
        assert from_env_vars == color_settings.enabled_on(output)
    else:
        assert output.isatty() == color_settings.enabled_on(output)

    color_settings.parse_args([arg])

    # Command-line trumps everything
    assert expected == color_settings.enabled_on(output)


@pytest.mark.parametrize(
    argnames="environment,expected",
    argvalues=[
        pytest.param({}, None, id="Empty"),
        pytest.param({"FORCE_COLOR": "1"}, True, id="FORCE_COLOR=1"),
        pytest.param({"NO_COLOR": "1"}, False, id="NO_COLOR=1"),
    ],
)
def test_color_settings_detect(environment: Mapping[str, str], expected: bool | None) -> None:

    color_settings = ColorSettings.detect(environment=environment)

    assert expected == color_settings.get_or_default(None)
