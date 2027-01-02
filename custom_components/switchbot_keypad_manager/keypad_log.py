"""Who unlocked, without a keypad bridge: the keypad keeps a log of every attempt, which can be read over Bluetooth.

Every read costs battery and keeps the keypad connected for 10 to 15 s, so the question is when it is worth it:
- The lock opens: read right away. This is the only clear sign, and it covers every normal unlock.
- The counter in the keypad's advertisements changes: read at most once per interval. It goes up with every attempt, but
  also after each connection and when nobody is there, in steps that look the same (measured on a Keypad Vision Pro).
  So this finds rejected attempts late rather than never, and the interval is up to the user.
- The action read_log: for automations that know better, for example somebody waiting in front of the door.

With a bridge only the action reads: the bridge reports the unlocks itself, and it has to let go of the keypad for every
read. Some keypads only connect to it again when a key is pressed (#11), so the next unlock could get lost.
"""
from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import datetime
import logging
import time

from homeassistant.core import CALLBACK_TYPE, Event, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_call_later, async_track_state_change_event
from homeassistant.util import dt as dt_util

from .const import ATTEMPT_EVENT, CONF_LOG_INTERVAL, CONF_LOG_LOCK, CONF_READ_LOG, KINDS, LOG_INTERVAL

_LOGGER = logging.getLogger(__name__)

KEEP = 200                       # records kept in Home Assistant
RECENT = 180                     # s; on the first read, older records go to the list but are no news for automations
NEWS_MAX = 86400                 # s; the same for later reads, which report everything since the read before
WAIT = 3                         # s the keypad needs to write an attempt to its log
RETRY = 20                       # s until the second try if the keypad did not answer after the lock opened
RETRY_COUNTER = 120              # s, the same after a change of the counter


class KeypadLog:
    """Log of one keypad: reads it, names the records and reports new ones."""

    def __init__(self, manager) -> None:
        self.manager = manager
        self.records: list[dict] = []        # newest first
        self._reading = asyncio.Lock()       # an automation and the timer may want to read at the same time
        self._read_at: float | None = None   # last read that worked
        self._timer: CALLBACK_TYPE | None = None
        self._next = 0.0

    @property
    def watching(self) -> bool:
        """Read without being asked? Never with a bridge, see above."""
        m = self.manager
        return bool(m.entry.options.get(CONF_READ_LOG)) and not m.bridge and not m.events_only

    @property
    def interval(self) -> float:
        """Seconds between two reads because of the counter, 0 = only the lock and the action."""
        return float(self.manager.entry.options.get(CONF_LOG_INTERVAL, LOG_INTERVAL)) * 60

    async def read(self) -> int:
        """Fetch new records, returns how many. What happened since the last read becomes an event."""
        m = self.manager
        async with self._reading:
            now = time.time()
            since = max(min(self._read_at or now, now) - RECENT, now - NEWS_MAX)
            known = {r["id"] for r in self.records}
            new = [self._named(r) for r in await m.keypad.read_log(known)]
            self._read_at, self._next = now, time.monotonic() + self.interval
            if not new:
                return 0
            self.records = [*new, *self.records][:KEEP]
            await m.save()
            unnamed = [r for r in new if r["person"] is None]
            for record in reversed(new):
                if record["kind"] in KINDS and since <= record["time"] <= time.time() + RECENT:
                    self._report(record)
            if any(r["person"] for r in unnamed):
                await m.save()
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
            if record["person"] is None:     # this unlock may just have assigned the credential to somebody
                record.update(self._named(record))
            return
        m.hass.bus.async_fire(ATTEMPT_EVENT, {
            "keypad": m.entry.title, "config_entry_id": m.entry.entry_id, "person": record["person"],
            "detail": record["detail"], "kind": record["kind"], "kind_text": m.t["kind"][record["kind"]],
            "result": record["result"], "time": when.isoformat()})

    # ---------- when to read ----------
    @callback
    def start(self) -> Callable[[], None]:
        """Listen to the lock. Returns what ends it."""
        lock = self.manager.entry.options.get(CONF_LOG_LOCK)
        if not self.watching or not lock:
            return self.stop
        unsubscribe = async_track_state_change_event(self.manager.hass, lock, self._lock_moved)

        @callback
        def stop() -> None:
            unsubscribe()
            self.stop()

        return stop

    @callback
    def _lock_moved(self, event: Event) -> None:
        old, new = event.data["old_state"], event.data["new_state"]
        if old and new and old.state in ("locked", "unlocking", "opening") and new.state in ("unlocked", "open"):
            self._plan(WAIT, retry=True)

    @callback
    def counter(self, old: int | None, new: int | None) -> None:
        """Counter from the advertisements."""
        if self.watching and self.interval and None not in (old, new) and old != new and not self._timer:
            self._plan(max(WAIT, self._next - time.monotonic()))

    @callback
    def _plan(self, delay: float, *, retry: bool = False) -> None:
        self.stop()

        async def read_now(_now: datetime) -> None:
            self._timer = None
            try:
                await self.read()
            except HomeAssistantError as err:    # asleep again, out of range, enrollment running
                _LOGGER.debug("%s: log not read: %s", self.manager.entry.title, err)
                self._next = time.monotonic() + min(self.interval, RETRY_COUNTER)
                if retry and not self._timer:
                    self._plan(RETRY)

        self._timer = async_call_later(self.manager.hass, delay, read_now)

    @callback
    def stop(self) -> None:
        if self._timer:
            self._timer()
            self._timer = None
