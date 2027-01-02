"""The keypad's log: who unlocked without a bridge, and when it is worth a read."""
import asyncio
from datetime import timedelta
import time
from unittest.mock import patch

import pytest
from pytest_homeassistant_custom_component.common import (
    async_capture_events, async_fire_time_changed, async_mock_service)

from homeassistant.util import dt as dt_util

from custom_components.switchbot_keypad_manager.const import ATTEMPT_EVENT, DOMAIN, UNLOCKED_EVENT
from custom_components.switchbot_keypad_manager.keypad import parse_log

PIN, FINGER, FACE, ALARM = 1, 3, 6, 5
OPENED, UNKNOWN, EXPIRED = 0, 2, 3


def line(ago, source, action, value, number=1):
    return b"\x01\x00\x00" + int(time.time() - ago).to_bytes(4, "big") + bytes([number, source, action, value, 0, 0])


async def call(hass, service, **data):
    return await hass.services.async_call(DOMAIN, service, data, blocking=True, return_response=True)


def test_parse():
    assert parse_log(line(0, FINGER, OPENED, 11))["kind"] == "fingerprint"
    assert parse_log(line(0, 9, 7, 1))["kind"] == "source_9"
    assert parse_log(b"\x01\x31" + bytes(13)) is None and parse_log(b"\x05") is None
    assert parse_log(line(0, 0xFF, 0xFF, 0xFF)) is None


async def test_unlock_from_the_log(hass, manager, keypad):
    unlocked, attempts = async_capture_events(hass, UNLOCKED_EVENT), async_capture_events(hass, ATTEMPT_EVENT)
    entry = (await call(hass, "enroll", person="Anna", what="thumb_left"))["entry"]
    slot = entry["keypad_slot"]
    keypad.log = [line(1, FINGER, OPENED, slot, 4), line(5, PIN, UNKNOWN, 255, 3), line(7, ALARM, 1, 1, 2),
                  line(90000, FINGER, OPENED, slot, 1)]
    result = await call(hass, "read_log")
    assert result["new"] == 4 and [r["person"] for r in result["log"]] == ["Anna", None, None, None]
    assert result["log"][2]["kind"] == "alarm" and result["log"][2]["result"] == "lockout"
    # yesterday's record is in the list, but it is no news
    assert [(e.data["person"], e.data["source"]) for e in unlocked] == [("Anna", "log")]
    assert [(e.data["kind"], e.data["result"]) for e in attempts] == [("pin", "unknown")]
    assert hass.states.get("sensor.front_door_last_unlock").state.startswith("Anna (left thumb) via Fingerprint")

    assert (await call(hass, "read_log"))["new"] == 0 and len(unlocked) == 1
    keypad.log.insert(0, line(0, FINGER, EXPIRED, slot, 5))
    assert (await call(hass, "read_log"))["new"] == 1
    assert attempts[-1].data["person"] == "Anna" and attempts[-1].data["result"] == "expired"


async def test_same_unlock_from_bridge_and_log(hass, manager, keypad):
    unlocked = async_capture_events(hass, UNLOCKED_EVENT)
    entry = (await call(hass, "enroll", person="Anna", what="face"))["entry"]
    hass.bus.async_fire("esphome.switchbot_keypad_unlock",
                        {"bridge": "keypad-bridge", "method": "face", "index": str(entry["slot"])})
    await hass.async_block_till_done()
    keypad.log = [line(1, FACE, OPENED, entry["keypad_slot"])]
    assert (await call(hass, "read_log"))["new"] == 1
    assert [e.data["source"] for e in unlocked] == ["bridge"]


async def test_unlock_that_assigns_a_credential_is_named(hass, manager, keypad):
    await manager.assign_unknown("fingerprint", "Anna", "thumb_left")
    keypad.log = [line(0, FINGER, OPENED, 12, 2), line(1, PIN, UNKNOWN, 255, 1)]
    assert [(r["person"], r["detail"]) for r in (await call(hass, "read_log"))["log"]] == [("Anna", "thumb_left"), (None, "")]


async def test_assign_unknown_pin_with_its_real_slot(hass, manager, keypad):
    """PIN 2 and PIN 12 both look like slot 2 through the bridge; the log tells them apart."""
    manager.entries.append(manager.new_entry("pin", 2, "Ben", "", keypad_slot=2, source="manual"))
    keypad.log = [line(1, PIN, OPENED, 12)]
    await call(hass, "read_log")
    assert manager.last["person"] is None
    await hass.services.async_call(DOMAIN, "assign_last", {"person": "Anna"}, blocking=True)
    assert manager.entries[1]["keypad_slot"] == 12 and manager.last["person"] == "Anna"


@pytest.fixture
def no_bridge(config):
    config["data"]["bridge"] = ""


@pytest.fixture
def watching(config, no_bridge):
    config["options"]["read_log"] = True


async def test_off_by_default(hass, no_bridge, manager, keypad):
    manager.log.counter(1, 2)
    assert manager.log._timer is None


LOCK = "lock.front_door"


async def wait(hass, seconds):
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=seconds))
    await hass.async_block_till_done()


@pytest.fixture
def with_lock(config, no_bridge):
    """No reads because of the counter, only because of the lock."""
    config["options"] |= {"read_log": True, "log_lock": LOCK, "log_interval": 0}


async def test_reads_when_the_lock_opens(hass, with_lock, manager, keypad):
    unlocked = async_capture_events(hass, UNLOCKED_EVENT)
    manager.entries.append(manager.new_entry("pin", 2, "Anna", "", keypad_slot=12, source="manual"))
    keypad.log = [line(1, PIN, OPENED, 12)]
    for state in ("unavailable", "unlocked", "locked"):       # back online and locking are no reason to read
        hass.states.async_set(LOCK, state)
        await hass.async_block_till_done()
    manager.log.counter(1, 2)
    assert manager.log._timer is None
    for state in ("unlocking", "unlocked"):
        hass.states.async_set(LOCK, state)
        await hass.async_block_till_done()
    assert not unlocked
    await wait(hass, 4)
    assert [e.data["person"] for e in unlocked] == ["Anna"]


@pytest.fixture
def lock_and_bridge(config):
    config["options"] |= {"read_log": True, "log_lock": LOCK, "log_interval": 5}


async def test_never_on_its_own_with_a_bridge(hass, lock_and_bridge, manager, keypad):
    """Every read pauses the bridge, and some keypads do not come back to it on their own (#11)."""
    pauses = async_mock_service(hass, "esphome", "keypad_bridge_keypad_pause")
    assert manager.bridge
    for state in ("locked", "unlocked"):
        hass.states.async_set(LOCK, state)
        await hass.async_block_till_done()
    manager.log.counter(1, 2)
    assert manager.log._timer is None
    await wait(hass, 3600)
    assert not keypad.sent and not pauses

    keypad.log = [line(1, PIN, OPENED, 12)]
    assert (await call(hass, "read_log"))["new"] == 1         # asked for: pauses the bridge and lets it go on
    assert [c.data["seconds"] for c in pauses] == [60, 0]


async def test_second_try_when_the_lock_opens(hass, with_lock, manager, keypad):
    unlocked = async_capture_events(hass, UNLOCKED_EVENT)
    keypad.log, keypad.refuse = [line(1, PIN, OPENED, 12)], "57001401"
    hass.states.async_set(LOCK, "locked")
    hass.states.async_set(LOCK, "unlocked")
    await hass.async_block_till_done()
    await wait(hass, 4)
    assert not unlocked and manager.log._timer
    keypad.refuse = ""
    await wait(hass, 30)
    assert len(unlocked) == 1 and manager.log._timer is None


async def test_counter_reads_once_per_interval(hass, watching, manager, keypad):
    """The counter also goes up after our own read: that must not lead to one read after the other."""
    now = [10000.0]
    with patch("custom_components.switchbot_keypad_manager.keypad_log.time.monotonic", lambda: now[0]), \
            patch("custom_components.switchbot_keypad_manager.keypad_log.async_call_later") as later:
        manager.log.counter(1, 2)
        manager.log.counter(2, 9)
        assert [c.args[1] for c in later.call_args_list] == [3]
        await later.call_args.args[2](None)
        now[0] += 100
        manager.log.counter(9, 10)                            # a wrong PIN looks the same: late, but not lost
        assert later.call_args.args[1] == 15 * 60 - 100
        manager.log._timer = None


async def test_everything_since_the_last_read_is_news(hass, manager, keypad):
    """The action may be called by an automation at any time, also long after the attempt."""
    attempts = async_capture_events(hass, ATTEMPT_EVENT)
    keypad.log = [line(600, PIN, UNKNOWN, 255, 1)]
    await call(hass, "read_log")
    assert not attempts                                       # first read: the past is no news
    manager.log._read_at -= 3600
    keypad.log[:0] = [line(300, PIN, UNKNOWN, 255, 4), line(1800, PIN, UNKNOWN, 255, 3),
                      line(7200, PIN, UNKNOWN, 255, 2)]
    assert (await call(hass, "read_log"))["new"] == 3
    assert len(attempts) == 2


async def test_two_reads_at_once_report_once(hass, manager, keypad):
    unlocked = async_capture_events(hass, UNLOCKED_EVENT)
    keypad.log = [line(1, PIN, OPENED, 12)]
    assert sorted(await asyncio.gather(manager.log.read(), manager.log.read())) == [0, 1]
    await hass.async_block_till_done()
    assert len(unlocked) == 1 and len(manager.log.records) == 1


async def test_silent_keypad_is_no_error(hass, watching, manager, keypad, caplog):
    keypad.refuse = "57001401"
    manager.log.counter(1, 2)
    await wait(hass, 4)
    assert "57001401" in "".join(keypad.sent) and "ERROR" not in caplog.text and manager.log._timer is None


async def test_advertisement_starts_a_read(hass, watching, manager, keypad):
    class Info:
        device = advertisement = None
        rssi = -60

    for number in (1, 1, 2):
        adv = type("Adv", (), {"data": {"data": {"battery": 70, "sequence_number": number}}})
        with patch("switchbot.parse_advertisement_data", return_value=adv):
            manager.handle_advertisement(Info, None)
        assert (manager.log._timer is not None) is (number == 2)


async def test_bridge_is_optional(hass, manager, keypad):
    """Options: an emptied bridge stays empty instead of falling back to the one of the setup."""
    assert manager.bridge == "keypad-bridge"
    flow = await hass.config_entries.options.async_init(manager.entry.entry_id)
    done = await hass.config_entries.options.async_configure(flow["flow_id"], {
        "read_log": True, "persons": [], "log_lock": LOCK, "log_interval": 5})
    assert done["type"] == "create_entry"
    await hass.async_block_till_done()
    manager = hass.config_entries.async_get_entry(manager.entry.entry_id).runtime_data
    assert manager.bridge == "" and manager.log.watching and manager.log.interval == 300
    hass.bus.async_fire("esphome.switchbot_keypad_unlock", {"method": "face", "index": "0"})
    await hass.async_block_till_done()
    assert not manager.last
