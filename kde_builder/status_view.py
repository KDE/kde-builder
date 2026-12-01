# SPDX-FileCopyrightText: 2015 Michael Pyne <mpyne@kde.org>
# SPDX-FileCopyrightText: 2023 - 2024 Andrew Shark <ashark@linuxcomp.ru>
# SPDX-FileCopyrightText: 2026 Christoph Martin <foss@c14n.ch>
#
# SPDX-License-Identifier: GPL-2.0-or-later


from kde_builder.console import stderr
from kde_builder.console.widgets import hide_progress_bar
from kde_builder.console.widgets import show_progress_bar


class StatusView:
    """
    Helper used to handle a generic "progress update" status for the module build, update, install, etc. processes.

    Currently, supports TTY output only, but it's not impossible to visualize
    extending this to a GUI or even web server as options.
    """

    def __init__(self) -> None:
        self.current_project_phase: str | None = None
        """
        We update progress bar percenatage for current project only for "build" phase, not for "install" phase.
        """

        self.current_project_cur_progress = -1
        self.current_project_full_progress = -1
        """
        The total amount of progress deemed possible.
        """
        self._status = ""
        """
        The "base" message to show as part of the update. E.g. "Compiling...".
        """

        # Records number of modules built stats
        self.mod_total = -1
        """
        Number of modules to be built.
        """
        self.mod_failed = 0
        """
        Number of modules not built successfully.
        """
        self.mod_success = 0
        """
        Number of modules built successfully.
        """
        self.mod_current = -1
        """
        The number of module that is currently built.
        """

    @property
    def status(self) -> str:
        return self._status

    @status.setter
    def status(self, value: str) -> None:
        self._status = stderr.colorize(value)

    def set_progress(self, new_progress) -> None:
        """Set the amount of progress made vs. the total progress possible."""
        old_progress = self.current_project_cur_progress
        self.current_project_cur_progress = new_progress

        if old_progress != new_progress:
            self.update()

    def reset_progress(self) -> None:
        self.current_project_cur_progress = -1
        self.current_project_full_progress = -1
        self.status = ""

    def update(self) -> None:
        """
        Send out the I/O needed to ensure the latest status is displayed.

        E.g. for TTY it clears the line and redisplays the current stats.
        """
        current_project_full_progress = self.current_project_full_progress

        mod_total, mod_success, mod_failed = self.mod_total, self.mod_success, self.mod_failed

        if mod_total > 1:
            mod_status_parts = []
            if mod_success:
                mod_status_parts.append(stderr.colorize(f"g[b[{mod_success}] built"))
            if mod_failed:
                mod_status_parts.append(stderr.colorize(f"r[b[{mod_failed}] failed"))
            mod_status_parts.append(f"{mod_total} projects")

            status_line = f"{self.status} ({", ".join(mod_status_parts)})"
        else:
            status_line = self.status

        if current_project_full_progress > 0:
            msg = f"{self.current_project_cur_progress * 100 / current_project_full_progress:.1f}%{status_line}"

        elif self.current_project_cur_progress < 0:
            msg = status_line
        else:
            spinner = "-\\|/"
            msg = spinner[self.current_project_cur_progress % len(spinner)] + status_line

        StatusView._clear_line_and_update(msg)
        # Avoid updating progress bar in "install" phase. We do this because the "install"
        # phase is run after "build" phase, and it resets the progress back to 0.
        # Otherwise, user will see progress bar ugly jumps back.
        if self.current_project_phase == "build":
            self.progress_bar_update()

    def progress_bar_update(self):
        mod_current = self.mod_current
        mod_total = self.mod_total
        current_project_full_progress = self.current_project_full_progress
        current_project_cur_progress = self.current_project_cur_progress

        passed_by_other_projects = int(100 * (mod_current - 1) / mod_total)

        if current_project_full_progress > 0:
            passed_by_current_project = int(100 * (current_project_cur_progress / current_project_full_progress) / mod_total)
            percent = passed_by_other_projects + passed_by_current_project
        else:
            percent = passed_by_other_projects
        show_progress_bar(percent)

    def progress_bar_disable(self):
        hide_progress_bar()

    @staticmethod
    def release_tty(msg: str = "", *, colorize: bool = True) -> None:
        """For TTY outputs, this clears the line (if we actually had dirtied it) so the rest of the program can resume output from where it'd been left off."""
        StatusView._clear_line_and_update(msg, colorize=colorize)

    @staticmethod
    def _clear_line_and_update(msg: str, *, colorize: bool = False) -> None:
        """
        Give escape sequence to return to column 1 and clear the entire line.

        Then print message and return to column 1 again in case somewhere else uses the tty.
        """
        stderr.print_if_tty(f"\033[1G\033[K{msg}\033[1G", end="", flush=True, colorize=colorize)
