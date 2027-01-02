"""Time limits: every kind, own periods, changing them later, and the keypad's clock."""
from datetime import timedelta
import time
from unittest.mock import AsyncMock, patch

import pytest
import voluptuous as vol

from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from custom_components.switchbot_keypad_manager.const import DOMAIN
from custom_components.switchbot_keypad_manager.keypad import Keypad, KeypadError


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


@pytest.mark.parametrize(("what", "group"), [("face", "05"), ("palm_left", "06")])
async def test_no_answer_leaves_no_face_or_palm_behind(hass, manager, keypad, what, group):
    keypad.silent = (f"570F52{group}02",)
    with pytest.raises(HomeAssistantError, match="not set: Keypad does not respond") as error:
        await call(hass, "enroll", person="Anna", what=what, validity="today")
    assert "may still be" not in str(error.value)
    assert not keypad.stored and not manager.entries
    assert keypad.sent[-2:] == [f"570F52{group}06", f"570F52{group}0300"]   # enrollment ended, slot deleted
    assert not any(c.startswith(f"570F52{group}05") for c in keypad.sent)   # never confirmed


@pytest.mark.parametrize("validity", ["today", "once_1w"])
@pytest.mark.parametrize("answer", ["refuse", "silent"])
async def test_pin_without_its_period_is_deleted(hass, manager, keypad, answer, validity):
    keypad.refuse, keypad.silent = ("570F520203", ()) if answer == "refuse" else ("", ("570F520203",))
    reason = "refused the time limit" if answer == "refuse" else "not set: Keypad does not respond"
    with pytest.raises(HomeAssistantError, match=reason) as error:
        await call(hass, "enroll", person="Anna", what="pin_custom", pin="482915", validity=validity)
    assert "may still be" not in str(error.value) and "482915" not in str(error.value)
    assert not keypad.stored and not manager.entries
    assert keypad.sent[-1] == "570F5202050A"   # the slot of the new PIN


@pytest.mark.parametrize("answer", ["refuse", "silent"])
async def test_finger_without_its_period_is_deleted(hass, manager, keypad, answer):
    """The period is sent before the capture, which cannot be stopped: a finger read meanwhile must not stay either."""
    keypad.early = True
    keypad.refuse, keypad.silent = ("570F520402", ()) if answer == "refuse" else ("", ("570F520402",))
    reason = "refused the time limit" if answer == "refuse" else "not set: Keypad does not respond"
    with pytest.raises(HomeAssistantError, match=reason) as error:
        await call(hass, "enroll", person="Anna", what="thumb_left", validity="today")
    assert "may still be" not in str(error.value)
    assert not keypad.stored and not manager.entries
    # deleted at once, and again when the keypad no longer scans; never confirmed
    assert keypad.sent[-4:] == ["570F5204030A", "570F530106", "570F530106", "570F5204030A"]
    assert not any(c.startswith("570F520405") for c in keypad.sent)


async def test_finger_capture_does_not_end(hass, manager, keypad):
    keypad.refuse = "570F520402"
    idle = AsyncMock(side_effect=[None, KeypadError("still busy")])   # before the start, after the refusal
    with (patch.object(Keypad, "_wait_idle", idle),
          pytest.raises(HomeAssistantError, match="refused the time limit.*may still be on the keypad")):
        await call(hass, "enroll", person="Anna", what="thumb_left", validity="today")
    assert keypad.sent[-1] == "570F5204030A" and not manager.entries


@pytest.mark.parametrize("stored", [True, False])
@pytest.mark.parametrize("answer", ["refuse", "silent"])
async def test_card_without_its_period(hass, manager, keypad, answer, stored):
    """An unconfirmed card is only deleted if the keypad counts it: deleting an empty slot breaks the card counter."""
    keypad.early = stored
    keypad.refuse, keypad.silent = ("570F520303", ()) if answer == "refuse" else ("", ("570F520303",))
    reason = "refused the time limit" if answer == "refuse" else "not set: Keypad does not respond"
    with pytest.raises(HomeAssistantError, match=reason) as error:
        await call(hass, "enroll", person="Anna", what="nfc_card", validity="today")
    assert "may still be" not in str(error.value)
    assert not keypad.stored and not manager.entries
    assert ("570F52030400" in keypad.sent) == stored
    assert not any(c.startswith("570F520307") for c in keypad.sent)   # never confirmed


@pytest.mark.parametrize("unknown", ["570F530100", "570F530301"])
async def test_card_is_not_deleted_blindly(hass, manager, keypad, unknown):
    """Card count or slot unknown: say so instead of risking the counter."""
    keypad.early, keypad.silent = True, ("570F520303", unknown)
    with pytest.raises(HomeAssistantError, match="may still be on the keypad"):
        await call(hass, "enroll", person="Anna", what="nfc_card", validity="today")
    assert not any(c.startswith("570F520304") for c in keypad.sent) and not manager.entries


async def test_error_says_when_the_credential_could_not_be_deleted(hass, manager, keypad):
    keypad.silent = ("570F520502", "570F520503")
    with pytest.raises(HomeAssistantError, match="may still be on the keypad"):
        await call(hass, "enroll", person="Anna", what="face", validity="today")
    assert not manager.entries


async def test_change_switch_off_and_on(hass, manager, keypad):
    entry = (await call(hass, "enroll", person="Anna", what="thumb_left", validity="today"))["entry"]
    slot = entry["keypad_slot"]
    manager.choice["entry"] = manager.label(entry)
    changed = (await call(hass, "set_validity", entry_id=entry["id"], validity="1w"))["entry"]
    start, end = keypad.stored["fingerprint", slot]
    assert end - start == 7 * 86400 and changed["valid_until"] == manager.entries[0]["valid_until"]
    assert manager.choice["entry"] == manager.label(manager.entries[0])   # still selected under its new label

    past = dt_util.now() - timedelta(days=1)
    await call(hass, "set_validity", valid_until=past.isoformat())        # entry from the "Entry" select
    start, end = keypad.stored["fingerprint", slot]
    assert start < end <= time.time() and len(manager.entries) == 1
    await call(hass, "set_validity", entry_id=entry["id"], validity="24h")
    assert keypad.stored["fingerprint", slot][1] > time.time()


async def test_change_fails(hass, manager, keypad):
    permanent = (await call(hass, "enroll", person="Anna", what="face"))["entry"]
    with pytest.raises(HomeAssistantError, match="without a time limit"):
        await call(hass, "set_validity", entry_id=permanent["id"], validity="today")
    limited = (await call(hass, "enroll", person="Anna", what="palm_left", validity="today"))["entry"]
    with pytest.raises(HomeAssistantError, match="valid until"):
        await call(hass, "set_validity", entry_id=limited["id"])
    with pytest.raises(vol.Invalid):
        await call(hass, "set_validity", entry_id=limited["id"], validity="permanent")
    before, keypad.refuse = limited["valid_until"], "570F520602"
    with pytest.raises(HomeAssistantError, match="refused"):
        await call(hass, "set_validity", entry_id=limited["id"], validity="1w")
    assert manager.entries[1]["valid_until"] == before


async def test_clock_refused_is_only_a_warning(hass, manager, keypad, caplog):
    """An older firmware without the clock command must still get its PINs."""
    keypad.refuse = "57000501"
    await call(hass, "enroll", person="Anna", what="pin_custom", pin="482915", validity="once_1w")
    assert "did not accept the time" in caplog.text and len(manager.entries) == 1
    assert "482915" not in caplog.text
