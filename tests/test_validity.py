"""Time limits."""
from custom_components.switchbot_keypad_manager.const import DOMAIN


async def call(hass, service, **data):
    return await hass.services.async_call(DOMAIN, service, data, blocking=True, return_response=True)


async def test_permanent_is_unchanged(hass, manager, keypad):
    entry = (await call(hass, "enroll", person="Anna", what="face", validity="permanent"))["entry"]
    assert entry["valid_until"] is None and keypad.stored["face", entry["keypad_slot"]] is None
    assert "570F5205010002" in keypad.sent and keypad.clock is None
