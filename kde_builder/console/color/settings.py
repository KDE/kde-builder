# SPDX-FileCopyrightText: 2026 Christoph Martin <foss@c14n.ch>
#
# SPDX-License-Identifier: GPL-2.0-or-later

import argparse
from typing import TYPE_CHECKING
from typing import Self

from kde_builder.console.color.clap import extract_color_arg
from kde_builder.console.color.clap import inject_color_args
from kde_builder.console.color.env_vars import get_color_from_env_vars
from kde_builder.console.protocols import OutputProtocol
from kde_builder.util.forceable import ForceableBool

if TYPE_CHECKING:
    from collections.abc import Iterable
    from collections.abc import Mapping


class ColorSettings:
    """Detect and configure color settings."""

    def __init__(
        self,
        *,
        from_env_vars: bool | None,
    ) -> None:
        self._from_env_vars = from_env_vars
        self._from_file_or_cli: ForceableBool | None = None

    @classmethod
    def detect(
        cls,
        *,
        environment: Mapping[str, str] | None = None,
    ) -> Self:
        """Detect color setting from environment variables."""
        return cls(
            from_env_vars=get_color_from_env_vars(
                None,
                environment=environment,
            ),
        )

    def enabled_on(self, output: OutputProtocol) -> bool:
        """
        Check whether color is enabled on the given output.

        Args:
            output: The output in question.

        Returns:
            A boolean that indicates whether to use color on the given output.

            If a command-line switch was found by `parse_args()`, its value is
            returned.

            If a configuration file setting was applied with `set_from_file()`,
            that value is returned.

            If the `from_env_vars` argument passed to the constructor was not
            None, its value is returned.

            Otherwise, `output.isatty()` is returned.
        """
        return self.get_or_default(output.isatty())

    def get_or_default[T](self, default: T) -> bool | T:
        """
        Get the current color setting, or fall back to the given default.

        Returns:
            A boolean that indicates whether color is enabled.

            If a command-line switch was found by `parse_args()`, its value is
            returned.

            If a configuration file setting was applied with `set_from_file()`,
            that value is returned.

            If the `from_env_vars` argument passed to the constructor was not
            None, its value is returned.

            Otherwise, `default` is returned.
        """
        if self._from_file_or_cli is not None:
            return self._from_file_or_cli.value

        if self._from_env_vars is not None:
            return self._from_env_vars

        return default

    def _set_configured(self, *, value: bool, force: bool) -> None:
        if self._from_file_or_cli is None:
            self._from_file_or_cli = ForceableBool("color", value, forced=force)
        else:
            self._from_file_or_cli.set_checked(value, force=force)

    def set_from_file(self, value: bool) -> None:
        self._set_configured(value=value, force=False)

    def _set_from_namespace(self, namespace: object) -> None:
        value = extract_color_arg(namespace, default=None)
        if value is not None:
            self._set_configured(value=value, force=True)

    @classmethod
    def inject_arg_defs(cls, parser: argparse.ArgumentParser) -> argparse.ArgumentParser:
        """Inject command-line parameter definitions into the given parser."""
        return inject_color_args(parser)

    def parse_args(
        self,
        args: Iterable[str] | None = None,
        *,
        prog: str = "kde-builder",
        add_help: bool = False,
        formatter_class: type[argparse.HelpFormatter] = argparse.RawDescriptionHelpFormatter,
    ) -> list[str]:
        """Parse command-line options and configure color settings accordingly."""
        parser = argparse.ArgumentParser(
            prog=prog,
            add_help=add_help,
            formatter_class=formatter_class,
        )

        self.inject_arg_defs(parser)

        namespace, unhandled_argv = parser.parse_known_args(args)

        self._set_from_namespace(namespace)

        return unhandled_argv
