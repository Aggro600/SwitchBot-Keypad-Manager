"""Constants for SwitchBot Keypad Manager."""
DOMAIN = "switchbot_keypad_manager"

CONF_KEYPAD_ENTRY = "keypad_entry"   # 1.x only: config entry of the SwitchBot integration (replaced by own connection)
CONF_ADDRESS = "address"             # Bluetooth address of the keypad
CONF_MODEL = "model"                 # "Keypad Vision" / "Keypad Vision Pro" (PySwitchbot model name)
CONF_KEY_ID = "key_id"
CONF_ENCRYPTION_KEY = "encryption_key"
KEYPAD_MODELS = ("Keypad Vision", "Keypad Vision Pro")
LOCK_MODELS = ("Lock Ultra", "Lock Ultra Max")   # lock settings (verified on a Lock Ultra and a Lock Ultra Max)
CONF_TYPE = "type"                   # "lock" for a lock-settings entry, "events" for an events-only keypad, missing = keypad
TYPE_EVENTS = "events"               # keypad without user management (e.g. Keypad Touch): unlock events of the bridge only
EVENT_MODELS = ("Keypad Touch", "Keypad")   # keypads the bridge supports, but whose management commands are unknown
CONF_BRIDGE = "bridge"               # "bridge" value in the keypad bridge event (ESPHome device name)
CONF_PERSONS = "persons"             # person.* entities offered in the person selection
CONF_AUTO_READ = "auto_read"         # read settings on start / every 12 h (off = only on the button or after a change)
CONF_READ_LOG = "read_log"           # read the keypad's log by itself: who unlocked, without a bridge
CONF_LOG_LOCK = "log_lock"           # lock entity: read the log as soon as it opens
CONF_LOG_INTERVAL = "log_interval"   # min between two reads because of the keypad's counter, 0 = never
LOG_INTERVAL = 15
AUTO_READ_DELAY = 180                # s after start: let Bluetooth settle first (issue #6)

BRIDGE_UNLOCK_EVENT = "esphome.switchbot_keypad_unlock"
BRIDGE_CONNECTION_EVENT = "esphome.switchbot_keypad_connection"   # bridge on_keypad_connection (issue #11)
UNLOCKED_EVENT = f"{DOMAIN}_unlocked"
ATTEMPT_EVENT = f"{DOMAIN}_attempt"   # from the keypad's log: an attempt that did not open

# Credential kinds, same names as the bridge "method"
PIN, NFC, FINGERPRINT, FACE, PALM = "pin", "nfc", "fingerprint", "face", "palm"
KINDS = (PIN, NFC, FINGERPRINT, FACE, PALM)

FINGERS = [f"{finger}_{side}" for side in ("right", "left")
           for finger in ("thumb", "index", "middle", "ring", "little")]
# Option of the "what" select -> (kind, detail)
WHAT_OPTIONS = {**{f: (FINGERPRINT, f) for f in FINGERS},
                "face": (FACE, ""), "palm_right": (PALM, "palm_right"), "palm_left": (PALM, "palm_left"), "pin_custom": (PIN, ""), "nfc_card": (NFC, "")}

# "once*" = one-time PIN, valid for one unlock within the window (issue #12)
VALIDITY_OPTIONS = ["permanent", "today", "24h", "1w", "1m", "once_today", "once", "once_1w", "once_1m"]
PERIOD_OPTIONS = ["today", "24h", "1w", "1m"]   # new period of a credential enrolled with a time limit
RULE_OPTIONS = ["always", "blocked", "event_only", "daytime", "weekdays", "someone_home"]
ENTRY_RULE_OPTIONS = ["inherit", "always", "blocked", "event_only", "time_window", "someone_home"]
DAY_NAMES = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DAYS_OPTIONS = ["all", "weekdays", "weekend", *DAY_NAMES, "off"]
WINDOWS = 3                                   # time windows per entry
WINDOW_DEFAULT = {"from": "06:00", "until": "22:00", "days": "all"}
NO_ENTRY = "none"
FALLBACK_OPTIONS = ["all", "allowed", "none"]
ENTRY_FALLBACK_OPTIONS = ["allowed", "blocked"]
