# SPDX-FileCopyrightText: 2026 Christoph Martin <foss@c14n.ch>
#
# SPDX-License-Identifier: GPL-2.0-or-later

import sys
from unittest.mock import Mock

import pytest

from kde_builder.console import ColorStream
from kde_builder.console.color.legacy import LegacyColorizer
from kde_builder.dependency_resolver import DependencyResolver
from kde_builder.dependency_resolver import DisplayMode
from kde_builder.module.module import Module


@pytest.fixture
def dependency_resolver():
    dr = DependencyResolver(module_resolver=Mock())
    dr.dependency_graph = {
        # Isolated
        "self-contained": {
            "build": True,
            "deps": {},
        },
        # Diamond-shaped
        "diamond-root": {
            "build": True,
            "deps": {
                "diamond-enabled": ...,
                "diamond-disabled": ...,
            },
        },
        "diamond-enabled": {
            "build": True,
            "deps": {
                "diamond-tip": ...,
            },
        },
        "diamond-disabled": {
            "build": False,
            "deps": {
                "diamond-tip": ...,
            },
        },
        "diamond-tip": {
            "build": True,
            "deps": {},
        },
        # Fan out
        "fan": {
            "build": True,
            "deps": {
                "fan-a": ...,
                "fan-b": ...,
                "fan-c": ...,
            },
        },
        "fan-a": {
            "build": True,
            "deps": {
                "fan-a-a": ...,
                "fan-a-b": ...,
            },
        },
        "fan-a-a": {
            "build": True,
            "deps": {},
        },
        "fan-a-b": {
            "build": True,
            "deps": {},
        },
        "fan-b": {
            "build": False,
            "deps": {
                "fan-b-a": ...,
                "fan-b-b": ...,
            },
        },
        "fan-b-a": {
            "build": True,
            "deps": {},
        },
        "fan-b-b": {
            "build": True,
            "deps": {},
        },
        "fan-c": {
            "build": True,
            "deps": {
                "fan-c-a": ...,
                "fan-c-b": ...,
            },
        },
        "fan-c-a": {
            "build": True,
            "deps": {},
        },
        "fan-c-b": {
            "build": True,
            "deps": {},
        },
        "fan-c-f": {
            "build": False,
            "deps": {},
        },
        # Other Things
        "superfluous": {
            "build": False,
            "deps": {},
        },
        "extra": {
            "build": False,
            "deps": {},
        },
        "not-built": {
            "build": False,
            "deps": {},
        },
    }

    return dr


@pytest.fixture
def selected_modules() -> list[Module]:

    def make_module(name: str) -> Module:
        m = Mock()
        m.name = name
        return m

    return [
        make_module(n)
        for n in [
            "self-contained",
            "fan",
            "diamond-root",
        ]
    ]


_LIST_OUTPUT = """
diamond-enabled
diamond-root
diamond-tip
fan
fan-a
fan-a-a
fan-a-b
fan-c
fan-c-a
fan-c-b
self-contained
""".lstrip()


def test_dependency_list(
    capsys: pytest.CaptureFixture,
    dependency_resolver: DependencyResolver,
    selected_modules: list[Module],
) -> None:

    color_stream = ColorStream(output=sys.stdout, legacy_colorizer=LegacyColorizer())

    reporter = DisplayMode.list_module_names.make_reporter(color_stream)

    dependency_resolver.walk_module_dependency_trees(reporter, selected_modules)

    assert _LIST_OUTPUT == capsys.readouterr().out


_PATHS_OUTPUT = """
self-contained
fan
fan fan-a
fan fan-a fan-a-a
fan fan-a fan-a-b
fan fan-c
fan fan-c fan-c-a
fan fan-c fan-c-b
diamond-root
diamond-root diamond-enabled
diamond-root diamond-enabled diamond-tip
""".lstrip()


def test_dependency_paths(
    capsys: pytest.CaptureFixture,
    dependency_resolver: DependencyResolver,
    selected_modules: list[Module],
) -> None:

    color_stream = ColorStream(output=sys.stdout, legacy_colorizer=LegacyColorizer())

    reporter = DisplayMode.list_full_paths.make_reporter(color_stream)

    dependency_resolver.walk_module_dependency_trees(reporter, selected_modules)

    assert _PATHS_OUTPUT == capsys.readouterr().out
