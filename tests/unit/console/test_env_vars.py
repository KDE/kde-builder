# SPDX-FileCopyrightText: 2026 Christoph Martin <foss@c14n.ch>
#
# SPDX-License-Identifier: GPL-2.0-or-later

import os

import pytest

from kde_builder.console.color.env_vars import get_color_from_env_vars
from kde_builder.console.color.env_vars import set_color_env_vars

env_vars = [
    "PYTHON_COLORS",
    "NO_COLOR",
    "FORCE_COLOR",
    "TERM",
]


@pytest.fixture
def _clear_env_vars(monkeypatch: pytest.MonkeyPatch):

    for env_var in env_vars:
        monkeypatch.delenv(env_var, raising=False)


def parametrize_get_color_from_env(fn):
    return pytest.mark.parametrize(
        argnames="env_var,value,expected",
        argvalues=[
            pytest.param("PYTHON_COLORS", "1", True, id="PYTHON_COLORS=1"),
            pytest.param("PYTHON_COLORS", "0", False, id="PYTHON_COLORS=0"),
            pytest.param("PYTHON_COLORS", "", None, id="PYTHON_COLORS=''"),
            pytest.param("NO_COLOR", "1", False, id="NO_COLOR=1"),
            pytest.param("NO_COLOR", "0", False, id="NO_COLOR=0"),
            pytest.param("NO_COLOR", "", None, id="NO_COLOR=''"),
            pytest.param("FORCE_COLOR", "1", True, id="FORCE_COLOR=1"),
            pytest.param("FORCE_COLOR", "0", True, id="FORCE_COLOR=0"),
            pytest.param("FORCE_COLOR", "", None, id="FORCE_COLOR=''"),
            pytest.param("TERM", "dumb", False, id="TERM=dumb"),
            pytest.param("TERM", "xterm", None, id="TERM=xterm"),
            pytest.param("TERM", "", None, id="TERM=''"),
        ],
    )(fn)


@parametrize_get_color_from_env
def test_get_color_from_env(
    _clear_env_vars,
    env_var: str,
    value: str,
    expected: bool | None,
) -> None:

    assert expected == get_color_from_env_vars(
        None,
        environment={
            env_var: value,
        },
    )


@parametrize_get_color_from_env
def test_get_color_from_env_falls_back_to_os_environ(
    _clear_env_vars,
    monkeypatch: pytest.MonkeyPatch,
    env_var: str,
    value: str,
    expected: bool | None,
) -> None:

    monkeypatch.setenv(env_var, value)

    assert expected == get_color_from_env_vars(None)


def test_set_color_env_vars(
    _clear_env_vars,
    subtests: pytest.Subtests,
):

    with subtests.test("True"):
        environment = {}

        set_color_env_vars(True, environment=environment)

        assert environment.get("NO_COLOR", None) is None
        assert environment.get("FORCE_COLOR", None) == "1"

        for env_var in env_vars:
            assert os.environ.get(env_var, None) is None

    with subtests.test("False"):
        environment = {}

        set_color_env_vars(False, environment=environment)

        assert environment.get("NO_COLOR", None) == "1"

        for env_var in env_vars:
            assert os.environ.get(env_var, None) is None


def test_set_color_env_vars_falls_back_to_os_environ(
    _clear_env_vars,
    monkeypatch: pytest.MonkeyPatch,
    subtests: pytest.Subtests,
):

    with subtests.test("True"):
        set_color_env_vars(True)

        assert os.environ.get("NO_COLOR", None) is None
        assert os.environ.get("FORCE_COLOR", None) == "1"

        monkeypatch.delenv("NO_COLOR", raising=False)
        monkeypatch.delenv("FORCE_COLOR", raising=False)

        for env_var in env_vars:
            assert os.environ.get(env_var, None) is None

    with subtests.test("False"):
        set_color_env_vars(False)

        assert os.environ.get("NO_COLOR", None) == "1"

        monkeypatch.delenv("NO_COLOR", raising=False)

        for env_var in env_vars:
            assert os.environ.get(env_var, None) is None
