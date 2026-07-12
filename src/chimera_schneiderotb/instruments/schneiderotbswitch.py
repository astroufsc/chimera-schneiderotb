# SPDX-FileCopyrightText: 2015-present William Schoenell <wschoenell@gmail.com>
# SPDX-License-Identifier: GPL-2.0-or-later
"""Switch driver for Schneider Advantys OTB I/O modules over Modbus/TCP."""

from chimera.core.chimeraobject import ChimeraObject
from chimera.interfaces.switch import Switch
from pymodbus.client import ModbusTcpClient


class SchneiderOTBSwitch(ChimeraObject, Switch):
    __config__ = {
        "device": None,
        "output": 6,  # which output bit to switch on/off
        "switch_timeout": None,  # max seconds to wait for a state change
    }

    def __init__(self):
        super().__init__()
        self.client = None

    def __start__(self):
        self.client = ModbusTcpClient(self["device"])

    def _get_otb_state(self):
        return self.client.read_holding_registers(100).registers[0]

    def _set_otb_state(self, state):
        self.client.write_register(100, state)
        return True

    def switch_on(self):
        if self.is_switched_on():
            return True
        if self._set_otb_state(self._get_otb_state() + (1 << self["output"])):
            self.switched_on()
            return True
        return False

    def switch_off(self):
        if not self.is_switched_on():
            return True
        if self._set_otb_state(self._get_otb_state() - (1 << self["output"])):
            self.switched_off()
            return True
        return False

    def is_switched_on(self):
        return self._get_otb_state() & (1 << self["output"]) != 0
