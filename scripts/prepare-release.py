#!/usr/bin/env python3

# SPDX-FileCopyrightText: 2026 Christoph Martin <foss@c14n.ch>
#
# SPDX-License-Identifier: GPL-2.0-or-later

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import Never

SUBSTITUTIONS_FILE = Path(__file__).parent.parent / "doc" / "substitutions.json"


def main(argv: Iterable[str]) -> Never:

    parser = argparse.ArgumentParser()
    parser.add_argument("version", type=str)
    parser.add_argument("--commit", action="store_true")
    parser.add_argument("--tag", action="store_true")

    namespace = parser.parse_args(argv)

    if match := re.fullmatch(r"v?(\d+)\.(\d+)(-rc\d+)?", namespace.version):
        version = f"v{match.group(1)}.{match.group(2)}"
        is_not_release_candidate = not match.group(3)
    else:
        print(f"{namespace.version} is not a valid version.")
        sys.exit(1)

    if is_not_release_candidate:
        update_substitutions(version, commit=namespace.commit)
    else:
        print(f"{version} is pre-release, not updating substitutions.")

    if namespace.tag:
        create_tag(version)

    check_latest_tag_against_version(version)

    sys.exit(0)


def update_substitutions(version: str, *, commit: bool = False) -> None:
    try:
        with SUBSTITUTIONS_FILE.open("r") as fd:
            data = json.load(fd)
    except FileNotFoundError:
        data = {}

    data["latest_tag"] = version

    with SUBSTITUTIONS_FILE.open("w") as fd:
        json.dump(data, fd, indent=2)
        print(file=fd)  # EOL at EOF

    if commit:
        subprocess.check_call(["git", "add", SUBSTITUTIONS_FILE])
        subprocess.check_call(["git", "commit", "-m", f"Update latest_tag substitution to {version}"])
        print(f"Committed changes to {SUBSTITUTIONS_FILE}.")
    else:
        print(f"Updated {SUBSTITUTIONS_FILE} without creating a new commit.")


def create_tag(version: str) -> None:
    try:
        subprocess.check_call(["git", "tag", version])
        print(f"Tagged latest commit as {version!r}.")
    except subprocess.CalledProcessError:
        print(f"Failed to tag latest commit!")


def check_latest_tag_against_version(version: str) -> None:

    latest_tag = subprocess.check_output(
        [
            "git",
            "describe",
            "--tag",
            "--abbrev=0",
            "--exclude=*-rc*",
        ],
        text=True,
    ).strip()

    if latest_tag != version:
        print(f"Mismatch between latest tag ({latest_tag}) and new version ({version})!")


if __name__ == "__main__":
    main(sys.argv[1:])
