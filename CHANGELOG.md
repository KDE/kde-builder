# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep A Changelog](https://keepachangelog.com/en/1.0.0/)
and parts of [Common Changelog](https://common-changelog.org/).

Some terminology used in this document:

- **Soft-deprecated** command-line options still work, but are no longer
  advertised in the command-line help and the online documentation.

  They are slated to be deprecated and subsequently removed in future releases.

## [v26.12] - 2026-12-26

> **Check your workflow if you were previously parsing `kde-builder` output!**

### Changed

- **Breaking:** Require Python versions 3.14 or later.

  *Andrew Shark* ([!145])

- **Breaking:** Print diagnostic messages to `STDERR` instead of `STDOUT`.

  *Aleix Pol, Christoph Martin* ([!172], [!175], [!177], [!180])

- Detect color setting for `STDERR` and `STDOUT` separately.

  *Christoph Martin* ([!184])

- Add Python version and path to `--show-info` output.

  *Andrew Shark* ([7e28979c])

- Colorize the build status in the `--dependency-tree` output.

  *Nathan Roset* ([!156])

- Print exception tracebacks in color when appropriate.

  *Christoph Martin* ([!145])

### Added

- Add `--dependency-nodes` and `--dependency-paths` command-line options for
  machine-readable dependency graph data.

  *Christoph Martin* ([!193])

- Support the `FORCE_COLOR` and `NO_COLOR` environment variables.

  *Christoph Martin* ([!146])

- Add `--git-push-protocol` command-line option.

  *Andrew Shark* ([!201])

### Deprecated

- Soft-deprecate `--colorful-output` and `--no-colorful-output`.

  *Andrew Shark* ([#247])

- Soft-deprecate `--dependency-tree-fullpath`.

  *Christoph Martin* ([!193])

- Soft-deprecate `--start-program`.

  *Christoph Martin* ([!203])

### Removed

- **Breaking:** Remove support for deprecated CMake generators.

  *Andrew Shark* ([10960a18])

- Remove the `--repository` command-line option from the docs.

  *Andrew Shark* ([!201])

### Fixed

- Only emit escape sequences when attached to a TTY.

  *Christoph Martin* ([!155])

- Don't install projects when `--build-system-only` is active.

  *Andrew Shark* ([!159])

- Ensure `--color` and `--no-color` command-line options take precedence over
  the corresponding configuration file setting.

  *Christoph Martin* ([!168])

- Ensure `--run-tests` invokes tests of CMake projects via `cmake`, passing in
  the absolute path to the build directory.

  *Christoph Martin* ([!204])

- Adapt TaskManager to Python 3.14 multiprocessing changes.

  *Andrew Shark* ([#224])

- Stop crashing when an already finished updater process cannot be killed.

  *Andrew Shark* ([#226])

- Ignore unset `DBUS_SESSION_BUS_ADDRESS` environment variable.

  *Oliver Beard* ([!134])

- Handle trailing comments when parsing vendor dependency data.

  *Shehriyar Qureshi* ([!141])

- Fix `--generate-qtcreator-project-config` section link in the docs.

  *Finley Watson* ([!198])



[v26.12]: https://invent.kde.org/sdk/kde-builder/-/tags/v26.12

[#224]: https://invent.kde.org/sdk/kde-builder/-/work_items/224
[#226]: https://invent.kde.org/sdk/kde-builder/-/work_items/226
[#247]: https://invent.kde.org/sdk/kde-builder/-/work_items/247

[!134]: https://invent.kde.org/sdk/kde-builder/-/merge_requests/134
[!141]: https://invent.kde.org/sdk/kde-builder/-/merge_requests/141
[!145]: https://invent.kde.org/sdk/kde-builder/-/merge_requests/145
[!146]: https://invent.kde.org/sdk/kde-builder/-/merge_requests/146
[!155]: https://invent.kde.org/sdk/kde-builder/-/merge_requests/155
[!156]: https://invent.kde.org/sdk/kde-builder/-/merge_requests/156
[!159]: https://invent.kde.org/sdk/kde-builder/-/merge_requests/159
[!168]: https://invent.kde.org/sdk/kde-builder/-/merge_requests/168
[!172]: https://invent.kde.org/sdk/kde-builder/-/merge_requests/172
[!175]: https://invent.kde.org/sdk/kde-builder/-/merge_requests/175
[!177]: https://invent.kde.org/sdk/kde-builder/-/merge_requests/177
[!180]: https://invent.kde.org/sdk/kde-builder/-/merge_requests/180
[!184]: https://invent.kde.org/sdk/kde-builder/-/merge_requests/184
[!193]: https://invent.kde.org/sdk/kde-builder/-/merge_requests/193
[!198]: https://invent.kde.org/sdk/kde-builder/-/merge_requests/198
[!201]: https://invent.kde.org/sdk/kde-builder/-/merge_requests/201
[!203]: https://invent.kde.org/sdk/kde-builder/-/merge_requests/203
[!204]: https://invent.kde.org/sdk/kde-builder/-/merge_requests/204

[10960a18]: https://invent.kde.org/sdk/kde-builder/-/commit/10960a18ec95b7ede74a38dfb07de8d7eca53493
[7e28979c]: https://invent.kde.org/sdk/kde-builder/-/commit/7e28979c58f4e55322d0445ac0d744b15620fc28



## [v26.10] - 2026-10-07

This is the first tagged release of KDE Builder.



[v26.10]: https://invent.kde.org/sdk/kde-builder/-/tags/v26.10
