# SPDX-FileCopyrightText: 2015-present William Schoenell <wschoenell@gmail.com>
# SPDX-License-Identifier: GPL-2.0-or-later
"""SchneiderOTB switch, fan and lamp against a pymodbus server on localhost."""

import asyncio
import functools
import logging
import random
import socket
import threading
import time

import pytest
from chimera.core.bus import Bus
from chimera.core.exceptions import ChimeraObjectException
from chimera.core.manager import Manager
from chimera.core.site import Site
from pymodbus.client import ModbusTcpClient
from pymodbus.constants import ExcCodes
from pymodbus.server import ModbusTcpServer
from pymodbus.simulator import DataType, SimData, SimDevice

from chimera_schneiderotb.instruments import schneiderotbswitch
from chimera_schneiderotb.instruments.schneiderotbfan import SchneiderOTBFan
from chimera_schneiderotb.instruments.schneiderotblamp import SchneiderOTBLamp
from chimera_schneiderotb.instruments.schneiderotbswitch import SchneiderOTBSwitch

READ_HOLDING_REGISTERS = 3
WRITE_SINGLE_REGISTER = 6


@pytest.fixture
def manager():
    bus = Bus(f"tcp://127.0.0.1:{random.randint(20000, 60000)}")
    bus_thread = threading.Thread(target=bus.run_forever, daemon=True)
    bus_thread.start()
    assert bus._bus_started.wait(5)
    manager = Manager(bus, site=Site())
    yield manager
    manager.shutdown()
    bus.shutdown()
    bus_thread.join(timeout=10)


@pytest.fixture
def chimera_log(caplog):
    # chimera's logger does not propagate to the root logger caplog listens on
    logger = logging.getLogger("chimera")
    logger.addHandler(caplog.handler)
    yield caplog
    logger.removeHandler(caplog.handler)


class FakeOTB:
    """Output register 100 on any unit id; records the unit ids that arrive."""

    def __init__(self, register):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            self.port = probe.getsockname()[1]
        self.unit_ids = []
        self.disconnects = 0
        self.fail = set()  # function codes answered with an exception reply
        device = SimDevice(
            id=0,  # 0 serves every unit id
            simdata=SimData(100, values=[register], datatype=DataType.REGISTERS),
            action=self._action,
        )
        self._loop = asyncio.new_event_loop()
        started = threading.Event()

        async def serve():
            self._server = ModbusTcpServer(
                device,
                address=("127.0.0.1", self.port),
                trace_pdu=self._trace_pdu,
                trace_connect=self._trace_connect,
            )
            await self._server.serve_forever(background=True)
            started.set()

        def run():
            asyncio.set_event_loop(self._loop)
            self._loop.run_until_complete(serve())
            self._loop.run_forever()

        self._thread = threading.Thread(target=run, daemon=True)
        self._thread.start()
        assert started.wait(5)

    async def _action(self, function_code, *args):
        if function_code in self.fail:
            return ExcCodes.DEVICE_FAILURE
        return None

    def _trace_pdu(self, sending, pdu):
        if not sending:
            self.unit_ids.append(pdu.dev_id)
        return pdu

    def _trace_connect(self, connected):
        if not connected:
            self.disconnects += 1

    def register(self):
        client = ModbusTcpClient("127.0.0.1", port=self.port)
        try:
            return client.read_holding_registers(100).registers[0]
        finally:
            client.close()

    def close(self):
        future = asyncio.run_coroutine_threadsafe(self._server.shutdown(), self._loop)
        future.result(5)
        self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(5)


@pytest.fixture
def otb(monkeypatch):
    fake = FakeOTB(register=0b100001)
    # the driver connects to port 502; point it at the fake instead
    monkeypatch.setattr(
        schneiderotbswitch,
        "ModbusTcpClient",
        functools.partial(ModbusTcpClient, port=fake.port),
    )
    yield fake
    fake.close()


def wait_for(predicate, timeout=5):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline and not predicate():
        time.sleep(0.05)
    return predicate()


def test_switches_one_bit_and_keeps_the_others(manager, otb):
    switch = manager.add_class(
        SchneiderOTBSwitch, "sw", {"device": "127.0.0.1", "output": 3}
    )
    events = []
    switch.switched_on += lambda: events.append("on")
    switch.switched_off += lambda: events.append("off")

    assert switch.is_switched_on() is False
    assert switch.switch_on() is True
    assert otb.register() == 0b101001
    assert switch.switch_on() is True
    assert otb.register() == 0b101001
    assert switch.switch_off() is True
    assert otb.register() == 0b100001
    assert wait_for(lambda: events == ["on", "off"]), events


def test_sends_unit_id_0_by_default(manager, otb):
    switch = manager.add_class(
        SchneiderOTBSwitch, "sw", {"device": "127.0.0.1", "output": 3}
    )
    switch.switch_on()
    assert otb.unit_ids and set(otb.unit_ids) == {0}


def test_sends_the_configured_unit_id(manager, otb):
    switch = manager.add_class(
        SchneiderOTBSwitch, "sw", {"device": "127.0.0.1", "output": 3, "unit_id": 5}
    )
    switch.switch_on()
    assert otb.unit_ids and set(otb.unit_ids) == {5}


def test_error_reply_on_read_is_named(manager, otb):
    switch = manager.add_class(SchneiderOTBSwitch, "sw", {"device": "127.0.0.1"})
    otb.fail.add(READ_HOLDING_REGISTERS)
    with pytest.raises(
        Exception, match=r"ChimeraException: OTB at 127.0.0.1 \(unit 0\): reading"
    ):
        switch.is_switched_on()


def test_error_reply_on_write_is_named(manager, otb):
    switch = manager.add_class(
        SchneiderOTBSwitch, "sw", {"device": "127.0.0.1", "output": 3}
    )
    events = []
    switch.switched_on += lambda: events.append("on")
    otb.fail.add(WRITE_SINGLE_REGISTER)
    with pytest.raises(Exception, match=r"ChimeraException: OTB .* writing"):
        switch.switch_on()
    time.sleep(0.5)
    assert events == []


def test_fan_and_lamp_resolve_as_the_cli_defaults(manager, otb):
    manager.add_class(SchneiderOTBFan, "fan", {"device": "127.0.0.1", "output": 1})
    manager.add_class(SchneiderOTBLamp, "lamp", {"device": "127.0.0.1", "output": 2})
    for location in ("/Fan/0", "/FanControl/0", "/Lamp/0", "/LampSwitch/0"):
        assert manager.get_proxy(location).ping(), location

    assert manager.get_proxy("/Fan/0").switch_on() is True
    assert otb.register() == 0b100011


def test_missing_device_fails_at_start(manager, chimera_log):
    with pytest.raises(ChimeraObjectException):
        manager.add_class(SchneiderOTBSwitch, "sw")
    assert "device is not set" in chimera_log.text


def test_stop_closes_the_connection(manager, otb):
    switch = manager.add_class(SchneiderOTBSwitch, "sw", {"device": "127.0.0.1"})
    switch.is_switched_on()
    manager.stop("/SchneiderOTBSwitch/sw")
    assert wait_for(lambda: otb.disconnects == 1)
