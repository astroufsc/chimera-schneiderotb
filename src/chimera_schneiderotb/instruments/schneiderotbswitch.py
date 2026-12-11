# SPDX-FileCopyrightText: 2015-present William Schoenell <wschoenell@gmail.com>
# SPDX-License-Identifier: GPL-2.0-or-later
"""Switch driver for Schneider Advantys OTB I/O modules over Modbus/TCP."""

from chimera.core.chimeraobject import ChimeraObject
from chimera.core.exceptions import ChimeraException
from chimera.core.lock import lock
from chimera.interfaces.switch import Switch
from pymodbus.client import ModbusTcpClient

# holding register with one bit per output
OUTPUT_REGISTER = 100


class SchneiderOTBSwitch(ChimeraObject, Switch):
    __config__ = {
        "device": None,  # host name or address of the OTB module
        "unit_id": 0,  # Modbus unit id: pymodbus 2 sent 0, pymodbus >= 3.7 sends 1
        "output": 6,  # which output bit to switch on/off
        "switch_timeout": None,  # max seconds to wait for a state change
    }

    def __init__(self):
        super().__init__()
        self.client = None

    def __start__(self):
        if not self["device"]:
            raise ChimeraException("device is not set: give the OTB module's address")
        self.client = ModbusTcpClient(self["device"])

    def __stop__(self):
        if self.client is not None:
            self.client.close()

    def _checked(self, response, action):
        if response.isError():
            raise ChimeraException(
                f"OTB at {self['device']} (unit {self['unit_id']}): {action}"
                f" register {OUTPUT_REGISTER} failed: {response}"
            )
        return response

    def _get_otb_state(self):
        response = self.client.read_holding_registers(
            OUTPUT_REGISTER, device_id=self["unit_id"]
        )
        return self._checked(response, "reading").registers[0]

    def _set_otb_state(self, state):
        response = self.client.write_register(
            OUTPUT_REGISTER, state, device_id=self["unit_id"]
        )
        self._checked(response, "writing")
        return True

    @lock
    def switch_on(self):
        if self.is_switched_on():
            return True
        if self._set_otb_state(self._get_otb_state() | (1 << self["output"])):
            self.switched_on()
            return True
        return False

    @lock
    def switch_off(self):
        if not self.is_switched_on():
            return True
        if self._set_otb_state(self._get_otb_state() & ~(1 << self["output"])):
            self.switched_off()
            return True
        return False

    def is_switched_on(self):
        return self._get_otb_state() & (1 << self["output"]) != 0
