# SPDX-FileCopyrightText: 2026 Andrew Shark <ashark@linuxcomp.ru>
# SPDX-FileCopyrightText: 2026 Christoph Martin <foss@c14n.ch>
#
# SPDX-License-Identifier: GPL-2.0-or-later

import os
from argparse import ArgumentParser
from dataclasses import dataclass
from dataclasses import field
from typing import Any


def add_bootstrap_arguments(parser: ArgumentParser) -> None:
    """
    We need to reuse that in the bootstrap parser, and in the cmd_line parser.

    This way we will be able to see bootstrap options in cmd_line parser.
    """
    parser.add_argument("--initial-setup", action="store_true", help="Installs Plasma env vars (~/.bashrc), required system pkgs, and a base config file")
    parser.add_argument("--install-distro-packages", action="store_true", help="Installs required system pkgs")
    parser.add_argument("--generate-config", action="store_true", help="Installs a base config file")
    parser.add_argument("--prompt-answer", nargs=1, help="Automatically answer when installing distro packages")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode")
    parser.add_argument("--log-level", type=lambda x: x.split("=", 2), action="append", help="Set specific logger to specific level")


@dataclass
class Option:
    """Single option specification."""

    name: str
    default: Any
    aliases: list[str] = field(default_factory=list)
    help: str = ""

    def dashed(self) -> list[str]:
        parts = [self.name, *self.aliases]
        dashed_parts = []
        for part in parts:
            if len(part) == 1:
                dashed_parts.append("-" + part)
            else:
                dashed_parts.append("--" + part)
        return dashed_parts


class OptionsSpec:
    """
    Options specification.

    Determines option names, their description and default values.
    """

    # There doesn't seem to be a great way to get this from CMake easily, but we can
    # reason that if there is a /usr/lib64 (and it's not just a compat symlink),
    # there will likely end up being a ${install-dir}/lib64 once kde-builder gets
    # done installing it
    libname = "lib"
    if os.path.isdir("/usr/lib64") and not os.path.islink("/usr/lib64"):
        libname = "lib64"
    if os.path.isdir("/usr/lib/x86_64-linux-gnu"):
        libname = "lib/x86_64-linux-gnu"

    # These options are exposed as cmdline options without parameters
    global_options_without_parameter = [
        Option(name="build-system-only", default="", help="Abort building a project just before the make command"),
        Option(name="reconfigure", default="", help="Run cmake or configure again, without cleaning the build directory"),
        Option(name="clean-build", aliases=["c"], default="", help="Start the build from scratch"),
        Option(name="clean-build-first", default="", help="Start the build from scratch of first project"),
        Option(name="metadata-only", default="", help="Only perform the metadata download process"),
        Option(name="pretend", aliases=["dry-run", "p"], default="", help="Dont actually take major actions, instead describe what would be done"),
    ]

    # These options are exposed as cmdline options that require some parameter
    global_options_with_parameter = [
        Option(name="binpath", default="", help="Set the environment variable PATH while building"),
        Option(name="branch", default="", help="Checkout the specified branch"),
        Option(name="branch-group", default="latest-kf6", help="General group from which you want projects to be chosen"),
        Option(name="build-dir", default=os.path.expanduser("~") + "/kde/build", help="The directory that contains the built sources"),
        Option(name="cmake-generator", default="", help="Which generator to use with CMake"),
        Option(name="cmake-options", default="", help="Flags to pass to CMake when creating the build system for the project"),
        Option(name="configure-flags", default="", help="Flags to pass to ./configure"),
        Option(name="cxxflags", default="-pipe", help="Flags to use for building the project"),
        Option(name="directory-layout", default="flat", help="Layout which kde-builder should use when creating source and build directories"),
        Option(name="dest-dir", default="${MODULE}", help="The name a project is given on disk"),
        Option(name="git-push-protocol", default="git", help="Transport protocol for pushing to KDE Git repositories"),
        Option(name="git-user", default="", help="Specify user identity for newly cloned projects"),
        Option(name="install-dir", default=os.path.expanduser("~") + "/kde/usr", help="Where to install the project after it is built"),
        Option(name="libname", default=libname, help="Default name of the installed library directory"),
        Option(name="libpath", default="", help="Set the environment variable LD_LIBRARY_PATH while building"),
        Option(name="log-dir", default=os.path.expanduser("~") + "/kde/log", help="Directory used to hold the log files generated by the script"),
        Option(name="make-install-prefix", default="", help="A command and its options to precede the make install command used to install projects"),  # Some people need sudo
        Option(name="make-options", default="", help="Pass command line options to the make command"),
        Option(name="meson-options", default="", help="Pass command line options to the meson configure command"),
        Option(name="niceness", aliases=["nice"], default=10, help="Priority kde-builder will set for itself"),
        Option(name="ninja-options", default="", help="Pass command line options to the ninja build command"),
        Option(name="num-cores", default="", help="Set the number of available CPUs"),  # Used for build constraints
        Option(name="num-cores-low-mem", default="2", help="Set the number of CPUs that is deemed safe for heavyweight or other highly-intensive projects"),  # Needs to be a string, not int
        Option(name="override-build-system", default="", help="Manually specify the correct build type"),
        Option(name="persistent-data-file", default="", help="Change where kde-builder stores its persistent data"),
        Option(name="qmake-options", default="", help="Options passed to the qmake command"),
        Option(name="qt-install-dir", default="", help="Where to install qt projects (modules) after build"),
        Option(name="remove-after-install", default="none", help="Delete the source and/or build directory after the project is successfully installed"),  # { none, builddir, all }
        Option(name="revision", default="", help="Checkout a specific numbered revision"),
        Option(name="source-dir", default=os.path.expanduser("~") + "/kde/src", help="Directory that stores the KDE sources"),
        Option(name="source-when-start-program", default="/dev/null", help="Source a file before starting the project"),
        Option(name="tag", default="", help="Download a specific release of a project"),
        Option(name="taskset-cpu-list", default="", help="Limit the build/install process to certain CPU cores"),
    ]

    # These options are exposed as cmdline options without parameters, and having the negatable form with "--no-".
    global_options_with_negatable_form = [
        Option(name="async", default=True, help="Perform source update and build process in parallel"),
        Option(name="check-self-updates", default=True, help="Show a message when kde-builder detects it is outdated"),
        Option(name="compile-commands-export", default=True, help="Generation of a compile_commands.json"),
        Option(name="compile-commands-linking", default=True, help="Creation of symbolic links from compile_commands.json to source directory"),
        Option(name="generate-clion-project-config", default=False, help="Generate a clion project config"),
        Option(name="generate-vscode-project-config", default=False, help="Generate a vscode project config"),
        Option(name="generate-qtcreator-project-config", default=False, help="Generate a qtcreator project config"),
        Option(name="hold-performance-profile", default=True, help="Use power-profiles-daemon to hold performance profile"),
        Option(name="hold-work-branches", default=True, help="Skip updating projects which are currently at work/* or mr/* branch"),
        Option(name="include-dependencies", default=True, help="Builds/Skip KDE-based dependencies"),
        Option(name="install-login-session", default=True, help="Install a login session"),
        Option(name="purge-old-logs", default=True, help="Automatically delete old log directories"),
        Option(name="run-tests", default=False, help="Built the projects with support for running their test suite"),
        Option(name="stop-on-failure", default=True, help="Stops/Does not stop the build as soon as a project fails to build"),
        Option(name="use-clean-install", default=False, help="Run make uninstall directly before running make install"),
        Option(name="use-idle-io-priority", default=False, help="Use lower priority for disk and other I/O"),
    ]

    # These options are exposed as cmdline options, but handled differently.
    global_options_with_extra_specifier = [
        Option(name="ignore-projects", aliases=["!"], default="", help="Do not include specified projects in the update/build process"),
        Option(name="targets", default={}, help="Specifies custom build targets"),
        Option(name="refresh-build", aliases=["r"], default="", help="Deprecated, use --clean-build instead"),
    ]

    # These options are used for internal state, they are _not_ exposed as cmdline options
    global_options_private = [
        Option(name="build-configs-dir", default=os.environ.get("XDG_STATE_HOME", os.path.expanduser("~") + "/.local/state") + "/sysadmin-repo-metadata/build-configs", help=""),
        Option(name="filter-out-phases", default="", help=""),
        Option(name="git-repository-base", default={"qt6-copy": "https://invent.kde.org/qt/qt/", "_": "fake/"}, help=""),
        Option(name="post-install-commands", default=[], help="List of commands to run after project install"),
        Option(name="repository", default="kde-projects", help=""),
        Option(name="set-env", default={}, help=""),  # dict of environment vars to set
        Option(name="use-projects", default="", help=""),
    ]

    phase_changing_options = [
        Option(name="build-only", default="", help="Only perform the build process"),
        Option(name="install-only", default="", help="Only perform the install process"),
        Option(name="no-build", default="", help="Do not build the sources"),
        Option(name="no-install", default="", help="Skip the install process"),
        Option(name="no-src", aliases=["S"], default="", help="Do not perform update source code"),
        Option(name="src-only", aliases=["s"], default="", help="Only perform update source code"),
        Option(name="uninstall", default="", help="Uninstalls the project"),
    ]

    non_context_options_without_parameter = [
        Option(name="list-installed", default="", help="Print installed projects and exit"),
        Option(name="no-metadata", aliases=["M"], default="", help="Skip the metadata download process"),
        Option(name="rebuild-failures", default="", help="Only those projects which failed to build on a previous run"),
    ]

    non_context_options_without_parameter_manually_handled = [
        Option(name="all-config-projects", default="", help="Select all projects defined in user config"),
        Option(name="all-kde-projects", default="", help="Select all known kde projects defined in metadata"),
        Option(name="install-login-session-only", default="", help="Skip updating and building everything and only install a login session"),
        Option(name="resume", default="", help="Resume after a build failure"),
        Option(name="R", default="", help="Resume after a build failure and start the build from scratch of first project"),
        Option(name="self-update", default="", help="Update kde-builder itself (only for git-managed installations of kde-builder)"),
        Option(name="show-info", default="", help="Show tool information"),
        Option(name="version", aliases=["v"], default="", help="Script information"),
    ]

    non_context_options_with_parameter = [
        Option(name="resume-after", aliases=["after", "a"], default="", help="Skips modules until just after the given project, then operates as normal"),
        Option(name="resume-from", aliases=["from", "f"], default="", help="Skips modules until just before the given project, then operates as normal"),
        Option(name="stop-after", aliases=["to"], default="", help="Stops just after the given project is reached"),
        Option(name="stop-before", aliases=["until"], default="", help="Stops just before the given project is reached"),
    ]

    non_context_options_with_parameter_manually_handled = [
        Option(name="query", default="", help="Query a parameter of the projects in the build list"),
        Option(name="rc-file", default="", help="Read configuration from filename instead of default"),
    ]

    non_context_options_with_extra_specifier = [
        Option(name="set-project-option-value", default="", help="Override an option in your configuration file for a specific project"),
        Option(name="d", default="", help="Builds KDE-based dependencies"),
        Option(name="D", default="", help="Skip KDE-based dependencies"),
        Option(name="run", aliases=["start-program"], default="", help="Start a program built with kde-builder"),
    ]

    @classmethod
    def all_global_options(cls) -> dict[str, Option]:
        ret = {}
        for option in cls.global_options_without_parameter:
            ret[option.name] = option
        for option in cls.global_options_with_parameter:
            ret[option.name] = option
        for option in cls.global_options_with_negatable_form:
            ret[option.name] = option
        for option in cls.global_options_with_extra_specifier:
            ret[option.name] = option
        for option in cls.global_options_private:
            ret[option.name] = option
        return ret

    @classmethod
    def all_global_options_defaults(cls) -> dict[str, Any]:
        ret = {}
        for option in cls.global_options_without_parameter:
            ret[option.name] = option.default
        for option in cls.global_options_with_parameter:
            ret[option.name] = option.default
        for option in cls.global_options_with_negatable_form:
            ret[option.name] = option.default
        for option in cls.global_options_with_extra_specifier:
            ret[option.name] = option.default
        for option in cls.global_options_private:
            ret[option.name] = option.default
        return ret

    @classmethod
    def all_global_options_names(cls) -> list[str]:
        ret = list(cls.all_global_options().keys())
        return ret

    @classmethod
    def all_possible_options_names(cls) -> list[str]:
        global_options = cls.all_global_options_names()
        phase_changing_options = [el.name for el in OptionsSpec.phase_changing_options]

        # Settings which have their command-line options defined externally:
        externally_defined_options = [
            "colorful-output",
        ]

        ret = sorted(global_options + phase_changing_options + externally_defined_options)
        return ret

    @classmethod
    def all_boolean_options_names(cls) -> list[str]:
        ret = [el.name for el in cls.global_options_with_negatable_form]

        # Settings which have their command-line options defined externally:
        ret += [
            "colorful-output",
        ]

        return ret

    @classmethod
    def get_option_by_name(cls, opt_name: str) -> Option:
        extra_specified_options = cls.global_options_with_extra_specifier + cls.non_context_options_with_extra_specifier
        for opt in extra_specified_options:
            if opt.name == opt_name:
                return opt
        raise KeyError(f"Option {opt_name} is not found in extra specified")
