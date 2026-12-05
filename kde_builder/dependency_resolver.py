# SPDX-FileCopyrightText: 2012, 2013, 2014, 2015, 2020, 2022, 2023 Michael Pyne <mpyne@kde.org>
# SPDX-FileCopyrightText: 2019 Johan Ouwerkerk <jm.ouwerkerk@gmail.com>
# SPDX-FileCopyrightText: 2023 - 2024 Andrew Shark <ashark@linuxcomp.ru>
# SPDX-FileCopyrightText: 2026 Christoph Martin <foss@c14n.ch>
#
# SPDX-License-Identifier: GPL-2.0-or-later


import argparse
import logging
import re
from abc import ABC
from abc import abstractmethod
from dataclasses import dataclass
from enum import StrEnum
from functools import cmp_to_key
from io import TextIOWrapper
from typing import TYPE_CHECKING
from typing import Any
from typing import Protocol
from typing import override

import kde_builder
from kde_builder.kb_exception import KBRuntimeError
from kde_builder.kb_exception import ProgramError
from kde_builder.module.module import Module
from kde_builder.module_resolver import ModuleResolver

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Iterable

    from kde_builder.console import ColorStream


logger_depres = logging.getLogger("dependency-resolver")

_ARG_DEST = "render_dependency_graph"

_ARG_GROUP_TITLE = "dependency graph rendering options"
_ARG_GROUP_DESC = """
Render (parts of) the dependency graph of the project selection and exit.

The output format of any option that does not use the phrase `pretty-print` in
its description is intended to be machine-readable and guaranteed to be stable.
"""


@dataclass
class Node:
    """A node in a dependency graph."""

    group_idx: int
    group_len: int

    depth: int

    module_name: str
    branch: str

    build: bool

    @property
    def is_last(self) -> bool:
        return (self.group_idx + 1) == self.group_len

    @property
    def is_root(self) -> bool:
        return self.depth == 0


class Reporter(Protocol):
    """Report a visited dependency graph node."""

    def report(self, node: Node) -> bool:
        """
        Report that a node in the dependency graph was visited.

        Returns:
            True if the DependencyResolver should descend into the children of
            the node, False otherwise.
        """
        pass

    def flush(self) -> None:
        pass


class _AbstractReporter(ABC):
    def __init__(self, color_stream: ColorStream) -> None:
        self._color_stream = color_stream

    @abstractmethod
    def report(self, node: Node) -> bool:
        pass

    def _print(self, text: str) -> None:
        self._color_stream.print(text, colorize=True)

    def flush(self) -> None:
        self._color_stream.flush()


class _TreePrettyReporter(_AbstractReporter):
    """Pretty-prints the dependency graph as a tree."""

    _ROOT_LEAF_MARKER = " ── "
    _NODE_LEAF_MARKER = "├── "
    _LAST_LEAF_MARKER = "└── "

    _ROOT_BRANCH_REPR = "    "
    _NODE_BRANCH_REPR = "│   "
    _LAST_BRANCH_REPR = "    "

    def __init__(self, color_stream: ColorStream) -> None:
        super().__init__(color_stream)

        self._branch_repr_prefix = ""
        self._branch_repr_stack: list[str] = []

    @override
    def report(self, node: Node) -> bool:

        depth_delta = (node.depth + 1) - len(self._branch_repr_stack)

        if depth_delta > 1:
            err = ProgramError("Skipped nodes when traversing dependency graph.")
            err.add_note(f"Max depth: {len(self._branch_repr_stack)}")
            err.add_note(f"Node depth: {node.depth}")
            raise err

        if node.is_root:
            branch_repr = self._ROOT_BRANCH_REPR
        elif node.is_last:
            branch_repr = self._LAST_BRANCH_REPR
        else:
            branch_repr = self._NODE_BRANCH_REPR

        if depth_delta == 0:
            self._branch_repr_stack[-1] = branch_repr
        elif depth_delta > 0:
            self._branch_repr_stack.append(branch_repr)
            self._branch_repr_prefix = "".join(self._branch_repr_stack[:-1])
        else:
            del self._branch_repr_stack[node.depth + 1 :]
            self._branch_repr_stack[-1] = branch_repr
            self._branch_repr_prefix = "".join(self._branch_repr_stack[:-1])

        if node.is_root:
            connector = self._ROOT_LEAF_MARKER
        elif node.is_last:
            connector = self._branch_repr_prefix + self._LAST_LEAF_MARKER
        else:
            connector = self._branch_repr_prefix + self._NODE_LEAF_MARKER

        if node.build:
            build_status = "g[built]"
        else:
            build_status = "r[not built]"

        if node.branch:
            build_status = f"{build_status}: {node.branch}"

        self._print(f"{connector}{node.module_name} ({build_status})")

        return True


class _FullPathReporter(_AbstractReporter):
    def __init__(
        self,
        color_stream: ColorStream,
        *,
        sep: str = " ",
    ) -> None:
        super().__init__(color_stream)

        self._sep = sep

        self._module_names: list[str] = []

    @override
    def report(self, node: Node) -> bool:

        depth_delta = (node.depth + 1) - len(self._module_names)

        if depth_delta > 1:
            err = ProgramError("Skipped nodes when traversing dependency graph.")
            err.add_note(f"Max depth: {len(self._module_names)}")
            err.add_note(f"Node depth: {node.depth}")
            raise err

        if depth_delta == 0:
            self._module_names[-1] = node.module_name
        elif depth_delta > 0:
            self._module_names.append(node.module_name)
        else:
            del self._module_names[node.depth + 1 :]
            self._module_names[-1] = node.module_name

        self._print(self._sep.join(self._module_names))

        return True


class _FilteredFullPathReporter(_FullPathReporter):
    def __init__(
        self,
        color_stream: ColorStream,
        *,
        filter: Callable[[Node], bool],
        sep: str = " ",
    ) -> None:
        super().__init__(color_stream, sep=sep)

        self._filter = filter

    @override
    def report(self, node: Node) -> bool:
        if self._filter(node):
            return super().report(node)

        return False


def _is_built(node: Node) -> bool:
    return node.build


class _ModuleNamesReporter(_AbstractReporter):
    def __init__(self, color_stream: ColorStream) -> None:
        super().__init__(color_stream)

        self._module_names: set[str] = set()

    @override
    def report(self, node: Node) -> bool:
        self._module_names.add(node.module_name)

        return True

    @override
    def flush(self) -> None:

        for module_name in sorted(self._module_names):
            self._print(module_name)

        super().flush()


class _FilteredModuleNamesReporter(_ModuleNamesReporter):
    def __init__(
        self,
        color_stream: ColorStream,
        *,
        filter: Callable[[Node], bool],
    ) -> None:
        super().__init__(color_stream)

        self._filter = filter

    @override
    def report(self, node: Node) -> bool:
        if self._filter(node):
            return super().report(node)

        return False


class DisplayMode(StrEnum):
    """How to display the dependency graph."""

    off = "OFF"
    """Do not display it at all."""

    tree_pretty = "--dependency-tree"
    """Pretty-print the dependency tree for the selected projects."""

    all_fullpath = "--dependency-tree-fullpath"
    """List full path for every dependency in the full project tree."""

    list_full_paths = "--dependency-paths"
    """List paths of all dependencies of the selected projects."""

    list_module_names = "--dependency-list"
    """List identifiers of all dependencies of the selected projects."""

    def make_reporter(self, color_stream: ColorStream) -> Reporter:
        match self:
            case self.tree_pretty:
                return _TreePrettyReporter(color_stream)
            case self.all_fullpath:
                return _FullPathReporter(color_stream, sep="/")
            case self.list_full_paths:
                return _FilteredFullPathReporter(color_stream, filter=_is_built)
            case self.list_module_names:
                return _FilteredModuleNamesReporter(color_stream, filter=_is_built)
            case _:
                raise ProgramError(f"{self} not handled")


def inject_dependency_graph_args(parser: argparse.ArgumentParser):
    """Inject dependency graph command-line option definitions into parser."""
    group = parser.add_argument_group(
        title=_ARG_GROUP_TITLE,
        description=_ARG_GROUP_DESC,
    )

    # Display modes are mutually exclusive.
    mutex = group.add_mutually_exclusive_group()

    mutex.add_argument(
        DisplayMode.tree_pretty.value,
        dest=_ARG_DEST,
        action="store_const",
        const=DisplayMode.tree_pretty,
        help="pretty-print the dependency tree for the selected projects",
    )

    mutex.add_argument(
        DisplayMode.all_fullpath.value,
        dest=_ARG_DEST,
        action="store_const",
        const=DisplayMode.all_fullpath,
        help=argparse.SUPPRESS,
    )

    mutex.add_argument(
        DisplayMode.list_full_paths.value,
        dest=_ARG_DEST,
        action="store_const",
        const=DisplayMode.list_full_paths,
        help="list paths of all dependencies of the selected projects",
    )

    mutex.add_argument(
        DisplayMode.list_module_names.value,
        dest=_ARG_DEST,
        action="store_const",
        const=DisplayMode.list_module_names,
        help="list identifiers of all dependencies of the selected projects",
    )


def parse_dependency_graph_args(
    args: Iterable[str],
    *,
    prog: str = "kde-builder",
    add_help: bool = False,
    formatter_class: type[argparse.HelpFormatter] = argparse.RawDescriptionHelpFormatter,
) -> tuple[DisplayMode, list[str]]:
    """Parse command-line arguments pertaining to dependency tree rendering."""
    parser = argparse.ArgumentParser(
        prog=prog,
        add_help=add_help,
        formatter_class=formatter_class,
    )

    inject_dependency_graph_args(parser)

    namespace, unhandled_args = parser.parse_known_args(args)

    display_mode = getattr(namespace, _ARG_DEST, None)
    if isinstance(display_mode, DisplayMode):
        return display_mode, unhandled_args
    else:
        return DisplayMode.off, unhandled_args


class DependencyResolver:
    """
    Handle resolving dependencies between modules.

    Each "module" from the perspective of this resolver is simply a module full name, as
    given by the KDE Project database (e.g. extragear/utils/kdesrc-build).
    """

    def __init__(self, module_resolver: ModuleResolver) -> None:
        self.dependencies_of: dict[str, dict[str, list[str]]] = {}

        self.module_resolver = module_resolver
        """
        ModuleResolver object, that will properly create a `Module` from a given kde-project module name. Used to support automatically adding dependencies to a build.
        """

        self.dependency_graph: dict[str, dict[str, Any]] = {}

    @staticmethod
    def _shorten_module_name(name: str) -> str:
        """
        Return the "short" module name of kde-project full project paths.

        E.g. "kde/kdelibs/foo" would be shortened to "foo".

        Args:
            name: A string holding the full module virtual path

        Returns:
            The module name.
        """
        name = re.sub(r"^.*/", "", name)  # Uses greedy capture by default
        return name

    def _add_dependency(self, dep_name: str, dep_branch: str, src_name: str, src_branch: str, dep_key: str = "+") -> None:
        """
        Add an edge in the dependency graph from ``dep_name`` (at the given branch) to ``src_name`` (at its respective branch).

        Use ``*`` as the branch name if it is not important.
        """
        # Initialize with dict if not already defined. The dict will hold
        #     "-": []  # list of explicit *NON* dependencies of item:branch
        #     "+": []  # list of dependencies of item:branch
        #
        # Each dependency item is tracked at the module:branch level, and there
        # is always at least an entry for module:*, where "*" means branch
        # is unspecified and should only be used to add dependencies, never
        # take them away.
        #
        # Finally, all (non-)dependencies in a list are also of the form
        # fullname:branch, where "*" is a valid branch.
        if f"{dep_name}:*" not in self.dependencies_of:
            self.dependencies_of[f"{dep_name}:*"] = {
                "-": [],
                "+": [],
            }

        # Create actual branch entry if not present
        if f"{dep_name}:{dep_branch}" not in self.dependencies_of:
            self.dependencies_of[f"{dep_name}:{dep_branch}"] = {
                "-": [],
                "+": [],
            }

        self.dependencies_of[f"{dep_name}:{dep_branch}"][dep_key].append(f"{src_name}:{src_branch}")

    def read_dependency_data(self, fh: TextIOWrapper) -> None:
        """
        Read in dependency data in a pseudo-Makefile format.

        See repo-metadata/kde-dependencies/.

        Args:
            fh: Filehandle to read dependencies from (should already be opened).

        Raises:
            KBRuntimeError: On malformed dependencies.
        """
        dependency_atom = re.compile(
            r"([^\[:\s]+)"  # (1) Capture anything not a [, :, or whitespace (dependent item)
            r"\s*"  # Clear whitespace we didn't capture
            r"(?:\["  # Open a non-capture group...
            r"([^]:\s]+)"  # (2) Capture branch name without brackets
            r"])?"  # Close group, make optional
            r"\s*"  # Clear whitespace we didn't capture
            r":"
            r"\s*"
            r"([^\s\[]+)"  # (3) Capture all non-whitespace (source item)
            r"(?:\s*\["  # Open a non-capture group...
            r"([^]\s]+)"  # (4) Capture branch name without brackets
            r"])?"  # Close group, make optional
            r"$",  # Ensure no trailing cruft.
        )

        for line in fh:
            line = line.split("#", 1)[0].strip()  # Remove comments, leading and trailing whitespace and newlines
            if not line:
                continue

            match = dependency_atom.match(line)
            if not match:
                raise KBRuntimeError(f"Invalid line {line} when reading dependency data.")

            dependent_item, dependent_branch, source_item, source_branch = match.groups()

            dependent_branch = dependent_branch or "*"  # If no branch, apply catch-all flag
            source_branch = source_branch or "*"

            # _shorten_module_name may remove negation marker so check now
            dep_key = "-" if source_item.startswith("-") else "+"
            source_item = source_item.removeprefix("-")  # remove negation marker if name already short

            source_item = self._shorten_module_name(source_item)
            dependent_item = self._shorten_module_name(dependent_item)

            self._add_dependency(dependent_item, dependent_branch, source_item, source_branch, dep_key)

        self._canonicalize_dependencies()

    def _canonicalize_dependencies(self) -> None:
        """
        Ensure that all stored dependencies are stored in a way that allows for reproducible dependency ordering.

        Assuming the same dependency items and same selectors are used.
        """
        for dependencies in self.dependencies_of.values():
            dependencies["-"] = sorted(dependencies["-"])
            dependencies["+"] = sorted(dependencies["+"])

    def _lookup_direct_dependencies(self, module_name: str, branch: str) -> dict:

        direct_deps = []
        exclusions = []

        module_dep_entry = self.dependencies_of.get(f"{module_name}:*", None)

        if module_dep_entry:
            logger_depres.debug(f"handling dependencies for: {module_name} without branch (*)")
            direct_deps.extend(module_dep_entry["+"])
            exclusions.extend(module_dep_entry["-"])

        if branch and branch != "*":
            module_dep_entry = self.dependencies_of.get(f"{module_name}:{branch}", None)
            if module_dep_entry:
                logger_depres.debug(f"handling dependencies for: {module_name} with branch ({branch})")
                direct_deps.extend(module_dep_entry["+"])
                exclusions.extend(module_dep_entry["-"])

        for exclusion in exclusions:
            # Remove only modules at the exact given branch as a dep.
            # However, catch-alls can remove catch-alls.
            # But catch-alls cannot remove a specific branch, such exclusions have
            # to also be specific.
            direct_deps = [direct_dep for direct_dep in direct_deps if direct_dep != exclusion]

        result = {
            "syntax_errors": 0,
            "trivial_cycles": 0,
            "dependencies": {},
        }

        for dep in direct_deps:
            dep_path, dep_branch = re.match(r"^([^:]+):(.*)$", dep).groups()
            if not dep_path:
                logger_depres.error(f"r[Invalid dependency declaration: b[{dep}]]")
                result["syntax_errors"] += 1
                continue
            dep_module_name = self._shorten_module_name(dep_path)
            if dep_module_name == module_name:
                logger_depres.debug(f"\tBreaking trivial cycle of b[{dep_module_name}] -> b[{module_name}]")
                result["trivial_cycles"] += 1
                continue

            if dep_module_name in result["dependencies"]:
                logger_depres.debug(f"\tSkipping duplicate direct dependency b[{dep_module_name}] of b[{module_name}]")
            else:
                if not dep_branch:
                    dep_branch = ""
                # work-around: wildcard branches are a don't care, not an actual
                # branch name/value
                if dep_branch == "" or dep_branch == "*":
                    dep_branch = None
                result["dependencies"][dep_module_name] = {
                    "branch": dep_branch,
                }
        return result

    def _run_dependency_vote(self) -> None:
        module_graph = self.dependency_graph
        for module_name in module_graph.keys():
            names = list(module_graph[module_name]["all_deps"]["items"].keys())
            for name in names:
                module_graph[name]["votes"][module_name] = module_graph[name]["votes"].get(module_name, 0) + 1
        return

    def _detect_dependency_cycle(self, dep_module_name, module_name):
        module_graph = self.dependency_graph
        dep_module_graph = module_graph[dep_module_name]
        if dep_module_graph.setdefault("traces", {}).get("status", None):
            if dep_module_graph["traces"]["status"] == 2:
                logger_depres.debug(f"Already resolved {dep_module_name} -- skipping")
                return dep_module_graph["traces"]["result"]
            else:
                if not kde_builder.is_testing:
                    logger_depres.error(f"Found a dependency cycle at: {dep_module_name} while tracing {module_name}")
                dep_module_graph["traces"]["result"] = 1
        else:
            dep_module_graph["traces"]["status"] = 1
            dep_module_graph["traces"]["result"] = 0

            names = list(dep_module_graph["deps"].keys())
            for name in names:
                if self._detect_dependency_cycle(name, module_name):
                    dep_module_graph["traces"]["result"] = 1
        dep_module_graph["traces"]["status"] = 2
        return dep_module_graph["traces"]["result"]

    def _check_dependency_cycles(self) -> int:
        module_graph = self.dependency_graph
        errors = 0

        # sorted() is used for module_graph.keys() because in perl the dict keys are returned in random way.
        # So for reproducibility while debugging, the sort was added there.
        # In python 3.7 the keys are returned in the order of adding them.
        # To be able to easily compare perl and python versions, I (Andrew Shark) sorted keys as it is done there.
        # After we drop perl version, we can remove the unneeded sorting.

        for module_name in sorted(module_graph.keys()):
            if self._detect_dependency_cycle(module_name, module_name):
                logger_depres.error(f"Somehow there is a circular dependency involving b[{module_name}]! :(")
                logger_depres.error("Please file a bug against repo-metadata about this!")
                errors += 1
        return errors

    def _copy_up_dependencies_for_module(self, module_name: str) -> None:
        module_graph = self.dependency_graph
        all_deps = module_graph[module_name]["all_deps"]

        if "done" in all_deps:
            logger_depres.debug(f"\tAlready copied up dependencies for b[{module_name}] -- skipping")
        else:
            logger_depres.debug(f"\tCopying up dependencies and transitive dependencies for item: b[{module_name}]")
            all_deps["items"] = {}

            names = module_graph[module_name]["deps"].keys()
            for name in names:
                if name in all_deps["items"]:
                    logger_depres.debug(f"\tAlready copied up (transitive) dependency on b[{name}] for b[{module_name}] -- skipping")
                else:
                    self._copy_up_dependencies_for_module(name)
                    copied = list(module_graph[name]["all_deps"]["items"])
                    for copy in copied:
                        if copy in all_deps["items"]:
                            logger_depres.debug(f"\tAlready copied up (transitive) dependency on b[{copy}] for b[{module_name}] -- skipping")
                        else:
                            all_deps["items"][copy] = all_deps["items"].get(copy, 0) + 1
                    all_deps["items"][name] = all_deps["items"].get(name, 0) + 1
            all_deps["done"] = all_deps.get("done", 0) + 1

    def _copy_up_dependencies(self) -> None:
        module_graph = self.dependency_graph
        for module_name in module_graph.keys():
            self._copy_up_dependencies_for_module(module_name)
        return

    def _detect_branch_conflict(self, module_name: str, branch: str | None) -> str | None:
        module_graph = self.dependency_graph
        if branch:
            sub_graph = module_graph[module_name]
            previously_selected_branch = sub_graph.get(branch, None)

            if previously_selected_branch and previously_selected_branch != branch:
                return previously_selected_branch

        return None

    @staticmethod
    def _get_dependency_path_of(module: Module) -> str:
        if module.is_kde_project():
            project_path = module.get_repopath()
        else:
            project_path = f"third-party/{module.name}"
        return project_path

    def _resolve_dependencies_for_module_description(self, module_desc: dict) -> dict:
        module_graph = self.dependency_graph
        module = module_desc["module"]
        module_name = module_desc["module_name"]
        branch = module_desc["branch"]
        pretty_branch = branch if branch else "*"
        include_dependencies = module.get_option("include-dependencies", bool) if module else False

        errors = {
            "syntax_errors": 0,
            "trivial_cycles": 0,
            "branch_errors": 0,
        }

        logger_depres.debug(f"Resolving dependencies for project: b[{module_name}]")

        for dep_module_name in sorted(module_graph[module_name]["deps"].keys()):
            dep_info = module_graph[module_name]["deps"][dep_module_name]
            dep_branch = dep_info["branch"]

            pretty_dep_branch = dep_branch if dep_branch else "*"

            logger_depres.debug(f"\tdep-resolv: b[{module_name}:{pretty_branch}] depends on b[{dep_module_name}:{pretty_dep_branch}]")

            dep_module_graph = module_graph.get(dep_module_name, None)

            if dep_module_graph:
                previously_selected_branch = self._detect_branch_conflict(dep_module_name, dep_branch)
                if previously_selected_branch:
                    logger_depres.error(f"r[Found a dependency conflict in branches (\"b[{previously_selected_branch}]\" is not \"b[{pretty_dep_branch}]\") for b[{dep_module_name}]! :(")
                    errors["branch_errors"] += 1
                else:
                    if dep_branch:
                        dep_module_graph["branch"] = dep_branch

            else:
                dep_module: Module | None = self.module_resolver.resolve_module_if_present(dep_module_name)
                if not dep_module:
                    # Still, we will place the graph entry, so that --dependency-tree could show the not-built project in tree.
                    module_graph[dep_module_name] = {
                        "votes": {},
                        "build": False,
                        "branch": "",
                        "deps": {},
                        "all_deps": {},
                        "module": None,
                        "traces": {},
                    }

                    continue

                dep_lookup_result = self._lookup_direct_dependencies(dep_module_name, dep_branch)

                errors["trivial_cycles"] += dep_lookup_result["trivial_cycles"]
                errors["syntax_errors"] += dep_lookup_result["syntax_errors"]

                module_graph[dep_module_name] = {
                    "votes": {},
                    "build": include_dependencies,
                    "branch": dep_branch,
                    "deps": dep_lookup_result["dependencies"],
                    "all_deps": {},
                    "module": dep_module,
                    "traces": {},
                }

                dep_module_desc = {
                    "module": dep_module,
                    "module_name": dep_module_name,
                    "branch": dep_branch,
                }

                if not module_graph[dep_module_name]["build"]:
                    # Even if dep_module_name is not _yet_ selected to be built, it still may be marked to be built in this run,
                    # if other projects include it as a dependency, or if it selected in command line.
                    logger_depres.debug(f" y[b[*] {module_name} depends on {dep_module_name}, but {dep_module_name} is not marked to be built (at least yet).")

                if dep_branch and (self._get_branch_of(dep_module) or "") != dep_branch:
                    wrong_branch = self._get_branch_of(dep_module) or "?"
                    logger_depres.error(f" r[b[*] {module_name} needs {dep_module_name}:{pretty_dep_branch}, not {dep_module_name}:{wrong_branch}]")
                    errors["branch_errors"] += 1

                logger_depres.debug(f"Resolving transitive dependencies for project: b[{module_name}] (via: b[{dep_module_name}:{pretty_dep_branch}])")
                resolv_errors = self._resolve_dependencies_for_module_description(dep_module_desc)

                errors["branch_errors"] += resolv_errors["branch_errors"]
                errors["syntax_errors"] += resolv_errors["syntax_errors"]
                errors["trivial_cycles"] += resolv_errors["trivial_cycles"]
        return errors

    def resolve_to_module_graph(self, modules: list[Module]) -> None:
        module_graph = self.dependency_graph

        errors = {
            "branch_errors": 0,
            "path_errors": 0,
            "trivial_cycles": 0,
            "syntax_errors": 0,
            "cycles": 0,
        }

        for module in modules:
            module_name = module.name
            branch = self._get_branch_of(module) or ""

            if module_name in module_graph and module_graph[module_name]:
                logger_depres.debug(f"Project pulled in previously through (transitive) dependencies: {module_name}")
                previously_selected_branch = self._detect_branch_conflict(module_name, branch)
                if previously_selected_branch:
                    logger_depres.error(f"r[Found a dependency conflict in branches (\"b[{previously_selected_branch}]\" is not \"b[{branch}]\") for b[{module_name}]! :(")
                    errors["branch_errors"] += 1
                elif branch:
                    module_graph[module_name]["branch"] = branch

                # May have been pulled in via dependencies but not yet marked for
                # build. Do so now, since it is listed explicitly in modules list.
                module_graph[module_name]["build"] = True
            else:
                dep_lookup_result = self._lookup_direct_dependencies(module_name, branch)

                errors["trivial_cycles"] += dep_lookup_result["trivial_cycles"]
                errors["syntax_errors"] += dep_lookup_result["syntax_errors"]

                module_graph[module_name] = {
                    "votes": {},
                    "build": True,
                    "branch": branch,
                    "module": module,
                    "deps": dep_lookup_result["dependencies"],
                    "all_deps": {},
                    "traces": {},
                }

                module_desc = {
                    "module_name": module_name,
                    "branch": branch,
                    "module": module,
                }

                resolv_errors = self._resolve_dependencies_for_module_description(module_desc)

                errors["branch_errors"] += resolv_errors["branch_errors"]
                errors["syntax_errors"] += resolv_errors["syntax_errors"]
                errors["trivial_cycles"] += resolv_errors["trivial_cycles"]

        path_errors = errors["path_errors"]
        if path_errors:
            logger_depres.error(f"Total of items which were not resolved due to path lookup failure: {path_errors}")

        branch_errors = errors["branch_errors"]
        if branch_errors:
            logger_depres.error(f"Total of branch conflicts detected: {branch_errors}")

        syntax_errors = errors["syntax_errors"]
        if syntax_errors:
            logger_depres.error(f"Total of encountered syntax errors: {syntax_errors}")

        if syntax_errors or path_errors or branch_errors:
            logger_depres.error("Unable to resolve dependency graph")
            module_graph.clear()
            return

        trivial_cycles = errors["trivial_cycles"]

        if trivial_cycles:
            logger_depres.debug(f"Total of \"trivial\" dependency cycles detected & eliminated: {trivial_cycles}")

        cycles = self._check_dependency_cycles()

        if cycles:
            logger_depres.error(f"Total of items with at least one circular dependency detected: {errors}")
            logger_depres.error("Unable to resolve dependency graph")

            errors["cycles"] = cycles
            module_graph.clear()
            return

        self._copy_up_dependencies()
        self.module_resolver.filter_out_unneeded_custom_qt_libs(self)
        self._run_dependency_vote()
        return

    def _descend_module_graph(self, node: Node, reporter: Reporter) -> None:

        if not reporter.report(node):
            return

        module_names = list(self.dependency_graph[node.module_name]["deps"].keys())

        depth = node.depth + 1
        group_len = len(module_names)

        for idx, module_name in enumerate(module_names):
            dependency_graph = self.dependency_graph[module_name]
            dependency = Node(
                group_idx=idx,
                group_len=group_len,
                depth=depth,
                module_name=module_name,
                branch=str(dependency_graph.get("branch", "")),
                build=bool(dependency_graph.get("build", False)),
            )

            self._descend_module_graph(dependency, reporter)

    def walk_module_dependency_trees(self, reporter: Reporter, modules: list[Module]) -> None:

        group_len = len(modules)

        for group_idx, module in enumerate(modules):
            dependency_graph = self.dependency_graph[module.name]
            node = Node(
                group_idx=group_idx,
                group_len=group_len,
                depth=0,
                module_name=module.name,
                branch=str(dependency_graph.get("branch", "")),
                build=bool(dependency_graph.get("build", False)),
            )

            self._descend_module_graph(node, reporter)

        reporter.flush()

    def _compare_build_order_depends(self, a, b) -> int:
        module_graph = self.dependency_graph

        # comparison results uses:
        # -1 if a < b
        # 0 if a == b
        # 1 if a > b

        a_votes = module_graph[a]["votes"]
        b_votes = module_graph[b]["votes"]

        # Enforce a strict dependency ordering.
        # The case where both are true should never happen, since that would
        # amount to a cycle, and cycle detection is supposed to have been
        # performed beforehand.

        b_depends_on_a = a_votes.get(b, 0)
        a_depends_on_b = b_votes.get(a, 0)
        order = -1 if b_depends_on_a else (1 if a_depends_on_b else 0)

        if order:
            return order

        # Assuming no dependency relation, next sort by "popularity":
        # the item with the most votes (back edges) is depended on the most
        # so it is probably a good idea to build that one earlier to help
        # maximise the duration of time for which builds can be run in parallel

        votes = len(b_votes) - len(a_votes)

        if votes:
            return votes

        # If there is no good reason to prefer one module over another,
        # simply sort by the order contained within the configuration file (if
        # present), which would be setup as the rc-file is read.

        a_rc_order: int = module_graph[a]["module"].create_id
        b_rc_order: int = module_graph[b]["module"].create_id
        config_order = (a_rc_order > b_rc_order) - (a_rc_order < b_rc_order)

        if config_order:
            return config_order

        # If the rc-file is not present then sort by name to ensure a reproducible
        # build order that isn't influenced by randomization of the runtime.
        return (a > b) - (a < b)

    def sort_modules_into_build_order(self) -> list[Module]:
        module_graph = self.dependency_graph
        resolved = list(module_graph.keys())
        built = [el for el in resolved if module_graph[el]["build"] and module_graph[el]["module"]]
        prioritised = sorted(built, key=cmp_to_key(self._compare_build_order_depends))
        modules = [module_graph[key]["module"] for key in prioritised]
        return modules

    @staticmethod
    def _get_branch_of(module: Module) -> str | None:
        """
        Determine checkout source of the given Module, ensure that the ref type is "branch" (as opposed to a detached HEAD), and return the branch name.

        When the ref_type is "branch", the branch name is returned. Otherwise, None is returned.
        """
        scm = module.scm

        ref_value, ref_type = scm.determine_preferred_checkout_source()
        if ref_type == "branch":
            return ref_value
        return None
