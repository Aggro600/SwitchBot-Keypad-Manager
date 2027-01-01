"""Unlocks reported by the keypad bridge."""
from pytest_homeassistant_custom_component.common import async_capture_events

from custom_components.switchbot_keypad_manager.const import UNLOCKED_EVENT


async def test_unlock_from_the_bridge(hass, manager):
    unlocked = async_capture_events(hass, UNLOCKED_EVENT)
    manager.entries.append(manager.new_entry("face", 3, "Anna", "", source="manual"))

    async def unlock(index, bridge="keypad-bridge"):
        hass.bus.async_fire("esphome.switchbot_keypad_unlock", {"bridge": bridge, "method": "face", "index": index})
        await hass.async_block_till_done()
        return unlocked[-1].data if unlocked else None

    assert await unlock("3", bridge="another") is None
    data = await unlock("3")
    assert (data["person"], data["decision"], data["allowed"], data["unlocks_off"]) == ("Anna", "open", None, False)
    assert (await unlock("4"))["person"] is None and manager.unassigned["slot"] == 4
    manager.unlocks_allowed = False
    data = await unlock("3")
    assert (data["decision"], data["allowed"], data["unlocks_off"]) == ("denied", False, True)
    assert manager.last["person"] == "Anna" and manager.unassigned is None
