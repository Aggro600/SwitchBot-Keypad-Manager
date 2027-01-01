"""Who unlocked, without a keypad bridge: the keypad keeps a log of every attempt, which can be read over Bluetooth.

Every read costs battery and keeps the keypad connected for 10 to 15 s.
"""
from __future__ import annotations

import asyncio
import time

from homeassistant.util import dt as dt_util

from .const import ATTEMPT_EVENT, KINDS

KEEP = 200                       # records kept in Home Assistant
RECENT = 180                     # s; on the first read, older records go to the list but are no news for automations
NEWS_MAX = 86400                 # s; the same for later reads, which report everything since the read before


class KeypadLog:
    """Log of one keypad: reads it, names the records and reports new ones."""

    def __init__(self, manager) -> None:
        self.manager = manager
        self.records: list[dict] = []        # newest first
        self._reading = asyncio.Lock()       # an automation and the timer may want to read at the same time
        self._read_at: float | None = None   # last read that worked

    async def read(self) -> int:
        """Fetch new records, returns how many. What happened since the last read becomes an event."""
        m = self.manager
        async with self._reading:
            now = time.time()
            since = max(min(self._read_at or now, now) - RECENT, now - NEWS_MAX)
            known = {r["id"] for r in self.records}
            new = [self._named(r) for r in await m.keypad.read_log(known)]
            self._read_at = now
            if not new:
                return 0
            self.records = [*new, *self.records][:KEEP]
            await m.save()
            for record in reversed(new):
                if record["kind"] in KINDS and since <= record["time"] <= time.time() + RECENT:
                    self._report(record)
            return len(new)

    def _named(self, record: dict) -> dict:
        """Store the name with the record: it stays right when the slot is used for somebody else later."""
        entry = self.manager.entry_for(record["kind"], record["keypad_slot"]) if record["kind"] in KINDS else None
        if entry and entry.get("source") == "home_assistant":
            created = dt_util.parse_datetime(entry["created"])
            if created and record["time"] < created.timestamp() - 60:
                entry = None                 # from before this credential was enrolled
        return {**record, "person": entry["person"] if entry else None,
                "detail": (entry.get("detail") or "") if entry else ""}

    def _report(self, record: dict) -> None:
        m, when = self.manager, dt_util.as_local(dt_util.utc_from_timestamp(record["time"]))
        if record["result"] == "opened":
            m.handle_log_unlock(record["kind"], record["keypad_slot"], when)
            return
        m.hass.bus.async_fire(ATTEMPT_EVENT, {
            "keypad": m.entry.title, "config_entry_id": m.entry.entry_id, "person": record["person"],
            "detail": record["detail"], "kind": record["kind"], "kind_text": m.t["kind"][record["kind"]],
            "result": record["result"], "time": when.isoformat()})
