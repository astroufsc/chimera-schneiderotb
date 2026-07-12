# SPDX-FileCopyrightText: 2015-present William Schoenell <wschoenell@gmail.com>
# SPDX-License-Identifier: GPL-2.0-or-later
"""Expose a Schneider OTB output as a calibration lamp."""

from chimera.interfaces.lamp import Lamp, LampSwitch

from chimera_schneiderotb.instruments.schneiderotbswitch import SchneiderOTBSwitch


class SchneiderOTBLamp(SchneiderOTBSwitch, LampSwitch, Lamp):
    """A calibration lamp driven through a Schneider OTB output.

    LampSwitch inherits the Switch on/off contract, so the switch
    implementation doubles as the lamp on/off control.
    """
