# SPDX-FileCopyrightText: 2026 Christoph Martin <foss@c14n.ch>
#
# SPDX-License-Identifier: GPL-2.0-or-later


import sys

from kde_builder.console.color.settings import ColorSettings

color_settings = ColorSettings.detect()

unhandled_argv = color_settings.parse_args(add_help=True)

print()

print("Color Enabled on STDOUT:", color_settings.enabled_on(sys.stdout))
print("Color Enabled on STDERR:", color_settings.enabled_on(sys.stderr))

if unhandled_argv:
    print("Unhandled argv:", unhandled_argv)

print()
