"""Tests against a fake keypad: everything above the Bluetooth connection is the real code."""
import sys
from unittest.mock import patch

import pytest
import pytest_socket
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.setup import async_setup_component

from custom_components.switchbot_keypad_manager.const import DOMAIN

if sys.platform == "win32":   # the Windows event loop needs sockets
    pytest_socket.disable_socket = lambda allow_unix_socket=False: None

BUSY = b"\x09"
GROUPS = {"02": "pin", "03": "nfc", "04": "fingerprint", "05": "face", "06": "palm"}


class FakeKeypad:
    """Answers the raw commands like a Keypad Vision Pro and remembers what it was sent."""

    def __init__(self) -> None:
        self.sent: list[str] = []
        self.refuse = ""                     # prefix of a command that is answered with 05
        self.silent: tuple[str, ...] = ()    # prefixes of commands that get no answer
        self.early = False                   # a scan is stored when it is complete, not only when it is confirmed
        self.clock: int | None = None
        self.stored: dict[tuple[str, int], tuple[int, int] | None] = {}
        self.log: list[bytes] = []           # newest first
        self._scan: tuple[str, int] | None = None
        self._polls: list[bytes] = []
        self._cursor = 0

    def update_from_advertisement(self, adv) -> None: ...

    async def release(self) -> None: ...

    def count(self, kind: str) -> int:
        return sum(1 for k, _ in self.stored if k == kind)

    def _slot(self, kind: str) -> int:
        return next(n for n in range(10 if kind in ("fingerprint", "pin") else 0, 99) if (kind, n) not in self.stored)

    async def raw_command(self, cmd: str, retry: int | None = None) -> bytes | None:
        self.sent.append(cmd)
        if self.refuse and cmd.startswith(self.refuse):
            return b"\x05"
        if cmd.startswith(self.silent):
            return None
        if cmd.startswith("57000501"):
            self.clock = int(cmd[8:], 16)
            return b"\x01"
        if cmd.startswith("57001401"):
            self._cursor = 0
            return b"\x01"
        if cmd == "57001403":
            self._cursor += 1
            return self.log[self._cursor - 1] if self._cursor <= len(self.log) else b"\x01\x31" + bytes(13)
        if cmd == "570F530100":
            return bytes([1, self.count("pin"), self.count("nfc"), self.count("fingerprint"), 0, 0, self.count("face"),
                          self.count("palm")])
        if cmd == "570F530106":
            reply = self._polls.pop(0) if len(self._polls) > 1 else self._polls[0] if self._polls else b"\x01" + bytes(6)
            if self.early and self._scan and reply != BUSY:
                self.stored.setdefault(self._scan, None)
                self._scan = None
            return reply
        if cmd.startswith("570F530301"):
            return b"\x01" if ("nfc", int(cmd[10:12], 16)) in self.stored else b"\x02"
        kind, action = GROUPS[cmd[6:8]], cmd[8:10]
        if kind == "pin":
            if action == "02":
                slot = self._slot(kind)
                self.stored[kind, slot] = None
                return bytes([1, 0x10, slot])
        elif action == "01":
            slot = self._slot(kind)
            done = {"fingerprint": b"\x01\x00\x00\x31", "nfc": b"\x01\x00\x01"}.get(kind, b"\x01\x00\x00\x00\x00\x01")
            self._scan, self._polls = (kind, slot), [BUSY, done]
            return bytes([1, slot])
        window = {"pin": "03", "nfc": "03", "fingerprint": "02", "face": "02", "palm": "02"}[kind]
        confirm = {"pin": None, "nfc": "07"}.get(kind, "05")   # a PIN is stored right away
        delete = {"pin": "05", "nfc": "04"}.get(kind, "03")
        if action == window:
            slot, period = int(cmd[10:12], 16), (int(cmd[12:20], 16), int(cmd[20:28], 16))
            if (kind, slot) in self.stored:
                self.stored[kind, slot] = period
            self._pending = period
            return b"\x01"
        if action == confirm:
            self.stored[self._scan] = getattr(self, "_pending", None)
            self._pending = None
            return b"\x01"
        if action == delete:
            self.stored.pop((kind, int(cmd[10:12], 16)), None)
            return bytes([1, self.count(kind)])
        return b"\x01"                       # 06: end enrollment


@pytest.fixture(autouse=True)
def _custom(enable_custom_integrations):
    """Load custom_components."""


@pytest.fixture(autouse=True)
def _no_bluetooth(hass):
    """Home Assistant's Bluetooth is not needed: the connection is replaced by the fake keypad."""
    hass.config.components.add("bluetooth")
    with (patch("homeassistant.components.bluetooth.async_register_callback", return_value=lambda: None),
          patch("homeassistant.components.bluetooth.async_last_service_info", return_value=None)):
        yield


@pytest.fixture(autouse=True)
def _no_waiting():
    """Skip the pauses between polls and retries."""
    async def sleep(_seconds):
        return None
    with patch("custom_components.switchbot_keypad_manager.keypad.asyncio.sleep", sleep):
        yield


@pytest.fixture
def keypad():
    fake = FakeKeypad()
    with patch("custom_components.switchbot_keypad_manager.keypad.Keypad._device", lambda self: fake):
        yield fake


@pytest.fixture
def config():
    """Data and options of the config entry; tests may change them before using `manager`."""
    return {"data": {"address": "AA:BB:CC:DD:EE:FF", "model": "Keypad Vision Pro", "key_id": "01",
                     "encryption_key": "00" * 16, "bridge": "keypad-bridge"},
            "options": {"auto_read": False}}


@pytest.fixture
async def manager(hass, keypad, config):
    entry = MockConfigEntry(domain=DOMAIN, version=2, title="Front door", unique_id="AA:BB:CC:DD:EE:FF", **config)
    entry.add_to_hass(hass)
    assert await async_setup_component(hass, "persistent_notification", {})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    yield entry.runtime_data
    assert await hass.config_entries.async_unload(entry.entry_id)
