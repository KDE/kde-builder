# SPDX-FileCopyrightText: 2026 Christoph Martin <foss@c14n.ch>
#
# SPDX-License-Identifier: GPL-2.0-or-later

import sys

from kde_builder.console.stream import Stream

stdout = Stream(sys.stdout)
stderr = Stream(sys.stderr)
