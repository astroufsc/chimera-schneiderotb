# SPDX-FileCopyrightText: 2015-present William Schoenell <wschoenell@gmail.com>
# SPDX-License-Identifier: GPL-2.0-or-later
"""Expose a Schneider OTB output as a fan (start/stop via the switch)."""

from chimera.interfaces.fan import FanControl

from chimera_schneiderotb.instruments.schneiderotbswitch import SchneiderOTBSwitch


class SchneiderOTBFan(SchneiderOTBSwitch, FanControl):
    """A fan driven through a Schneider OTB output.

    FanControl inherits the Switch on/off contract, so the switch
    implementation doubles as the fan start/stop control.
    """
