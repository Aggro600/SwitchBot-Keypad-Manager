"""Unlocks reported by the keypad bridge."""
from unittest.mock import patch

from pytest_homeassistant_custom_component.common import MockConfigEntry, async_capture_events

from custom_components.switchbot_keypad_manager.const import DOMAIN, UNLOCKED_EVENT


async def test_setup_does_not_guess_the_bridge(hass, manager):
    """The only ESPHome device may be a Bluetooth proxy. As the bridge it would stop the reading of the log."""
    MockConfigEntry(domain="esphome", data={"device_name": "bluetooth-proxy"}).add_to_hass(hass)
    with patch("custom_components.switchbot_keypad_manager.config_flow.discovered_keypads",
               return_value={"11:22:33:44:55:66": "Keypad Vision"}):
        flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
        form = await hass.config_entries.flow.async_configure(flow["flow_id"], {"next_step_id": "keypad"})
    key, field = next((k, v) for k, v in form["data_schema"].schema.items() if k == "bridge")
    assert field.config["options"] == ["bluetooth-proxy"]     # offered, but not selected
    assert not key.description and form["data_schema"]({"address": "11:22:33:44:55:66"}).get("bridge") is None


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
