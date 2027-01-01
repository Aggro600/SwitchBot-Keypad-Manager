"""Time limits: every kind, own periods, and the keypad's clock."""
from datetime import timedelta
import time

import pytest

from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from custom_components.switchbot_keypad_manager.const import DOMAIN


async def call(hass, service, **data):
    return await hass.services.async_call(DOMAIN, service, data, blocking=True, return_response=True)


@pytest.mark.parametrize(("what", "kind"), [("pin_custom", "pin"), ("thumb_left", "fingerprint"), ("nfc_card", "nfc"),
                                            ("face", "face"), ("palm_left", "palm")])
async def test_limited_for_every_kind(hass, manager, keypad, what, kind):
    pin = {"pin": "482915"} if kind == "pin" else {}
    entry = (await call(hass, "enroll", person="Anna", what=what, validity="24h", **pin))["entry"]
    start, end = keypad.stored[kind, entry["keypad_slot"]]
    assert end - start == 86400 and abs(start - time.time()) < 5
    assert abs(keypad.clock - time.time()) < 5
    # the clock is set before the credential is started, so it is right when the keypad checks the period
    clock = next(i for i, c in enumerate(keypad.sent) if c.startswith("57000501"))
    begin = next(i for i, c in enumerate(keypad.sent) if c.startswith("570F52") and c[8:10] in ("01", "02"))
    assert clock < begin


async def test_permanent_is_unchanged(hass, manager, keypad):
    entry = (await call(hass, "enroll", person="Anna", what="face", validity="permanent"))["entry"]
    assert entry["valid_until"] is None and keypad.stored["face", entry["keypad_slot"]] is None
    assert "570F5205010002" in keypad.sent and keypad.clock is None


async def test_own_period(hass, manager, keypad):
    start, end = (dt_util.now().replace(microsecond=0) + timedelta(days=d) for d in (2, 4))
    entry = (await call(hass, "enroll", person="Anna", what="face", valid_from=start.isoformat(),
                        valid_until=end.isoformat()))["entry"]
    assert keypad.stored["face", entry["keypad_slot"]] == (start.timestamp(), end.timestamp())
    # without a time zone it is the one of Home Assistant
    entry = (await call(hass, "enroll", person="Anna", what="palm_left",
                        valid_until=end.replace(tzinfo=None).isoformat()))["entry"]
    assert keypad.stored["palm", entry["keypad_slot"]][1] == end.timestamp()


@pytest.mark.parametrize("period", [{"valid_from": 4, "valid_until": 2}, {"valid_until": -1}, {"valid_from": 1}])
async def test_impossible_period(hass, manager, keypad, period):
    period = {k: (dt_util.now() + timedelta(days=d)).isoformat() for k, d in period.items()}
    with pytest.raises(HomeAssistantError):
        await call(hass, "enroll", person="Anna", what="face", **period)
    assert not keypad.sent and not manager.entries


async def test_refused_period_leaves_no_face_behind(hass, manager, keypad):
    keypad.refuse = "570F520502"
    with pytest.raises(HomeAssistantError, match="refused the time limit"):
        await call(hass, "enroll", person="Anna", what="face", validity="today")
    assert not keypad.stored and not manager.entries
    assert "570F52050300" in keypad.sent


async def test_clock_refused_is_only_a_warning(hass, manager, keypad, caplog):
    """An older firmware without the clock command must still get its PINs."""
    keypad.refuse = "57000501"
    await call(hass, "enroll", person="Anna", what="pin_custom", pin="482915", validity="once_1w")
    assert "did not accept the time" in caplog.text and len(manager.entries) == 1
    assert "482915" not in caplog.text
