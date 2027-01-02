# SwitchBot Keypad Manager

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5?style=for-the-badge)](https://hacs.xyz/docs/faq/custom_repositories)
[![Validate](https://img.shields.io/github/actions/workflow/status/Aggro600/SwitchBot-Keypad-Manager/validate.yml?style=for-the-badge&label=validate)](https://github.com/Aggro600/SwitchBot-Keypad-Manager/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-22c55e?style=for-the-badge)](LICENSE)

**Manage the users of a SwitchBot Keypad Vision / Vision Pro directly from Home Assistant** – enroll and delete
fingerprints, faces, palms, PIN codes and NFC cards, see *who* unlocked *how*, and optionally let Home Assistant
**approve or deny every keypad unlock** with per-person rules – with an automatic fallback when Home Assistant is down.

[Deutsche Anleitung](README.de.md)

## Features

- **Enroll on the keypad from Home Assistant** – pick a person and what to enroll (10 fingers, face, left/right palm,
  PIN code, NFC card), run *Enroll credential*, go to the keypad. Slot and name are stored automatically.
- **Delete – always on the keypad *and* in the list**, also credentials that were not enrolled here. Unknown ones
  appear in the selection as *Unknown – Face 1*, *Unknown – PIN code 1* …; the integration finds the keypad slot itself
  (the keypad reports the remaining count on delete). **Delete everything** clears keypad and list.
- **Edit** an entry – wrong person or wrong finger? Select the entry (person and finger are pre-filled), change them, run *Update credential*.
- **Administrators only** – everything that changes credentials on the keypad is an admin-only action
  (enroll, update, delete, delete everything, assign, sync, cancel). A guest dashboard cannot touch the door.
  PIN codes are only passed to the action and are never stored, shown, logged or returned.
- **Time limits** for every kind of credential (today, 24 h, 1 week, 1 month or your own from/until) and one-time PINs (one unlock within today, 24 h, 1 week or 1 month). The period can be changed later without enrolling again.
- **Who unlocked how** – "Anna (right thumb) via Fingerprint · 08:15" as a sensor, a logbook entry and an event
  for your automations.
- **Approval with fallback (optional)** – per person: *always*, *blocked*, *automation only*, *only 6:00–22:00*,
  *only weekdays 7:00–19:00*, *only when someone is home* – and **per credential** (overrides the person):
  *always open*, *blocked*, *automation only* (never opens, only triggers your automations), *time window*
  (up to 3 windows per entry, each from/until + every day / weekdays / weekend / a single day; opens if one matches),
  *only when someone is home*. If Home Assistant is not connected or does not answer
  within 2 s, the bridge falls back – by default it opens for every recognised credential, or (your choice) only
  for entries allowed for the fallback, or for nobody. The fallback policy is stored on the bridge.
- **Sync** – compares the counts stored on the keypad with the list and shows credentials without a name
  (e.g. created in the SwitchBot app). Assign them by unlocking once and pressing *Assign last unlock*. Unknown
  credentials have their own rule (also *automation only*) – e.g. "every unlock only runs my door script".
- **Keypad status** – battery, charging, lockout / tamper / duress alarm, low/high temperature, doorbell event and
  radar trigger values, read from the keypad's Bluetooth advertisements (no connection, no SwitchBot integration needed).
- **Keypad settings** – detection trigger and sensitivity, deactivation interval, fast unlock, voice and signal tone
  volume, voice language, key tone, backlight and brightness, lock button, tamper alarm, disable the keypad – the same
  as in the SwitchBot app.
- **Lock Ultra / Lock Ultra Max settings** (add the lock as a second entry) – motor speed (fast / normal / quiet), LED light, sound,
  auto-lock and its delay, pause auto-lock, half lock, the button on the lock (press, action), iBeacon and the whole
  **night mode** (from/until, speed, sound, lock at start, full/half lock, auto-lock, auto-unlock).
- **Selection only** – everything works with dropdowns and action buttons; free text is optional (new person name).
- Several keypads: add the integration once per keypad.
- **Keypad Touch / Keypad (events only)** – keypads the bridge supports, but whose user management is unknown, can be
  added without key and Bluetooth connection. Keep adding credentials in the SwitchBot app; in Home Assistant you give the
  slots names – then *last unlock*, rules and approval work. See [Keypad Touch](#keypad-touch-events-only).

## How it works

```
             enroll / delete / count (BLE, encrypted)
 Home Assistant ───────────────────────────────────────────► Keypad Vision (Pro)
   │  own connection: PySwitchbot + HA Bluetooth / proxies         │ unlock
   │                                                               ▼
   │  ◄── event: who/how ───  ESP32 "keypad bridge" (ESPHome) ◄────┘
   │  ─── approve / deny ──►        │ relays the unlock (BLE)
   │                                ▼
   │                         SwitchBot Lock (Ultra, Pro, …)
```

- **Credential management** uses the BLE commands of the keypad (documented in [docs/PROTOCOL.md](docs/PROTOCOL.md)).
  The integration has its **own connection**: a PySwitchbot `SwitchbotKeypadVision` device (the library that ships
  with Home Assistant) with the keypad's encryption key, talking through Home Assistant's Bluetooth – adapters and
  ESPHome Bluetooth proxies. The key is retrieved once with your SwitchBot account in the setup dialog (not stored)
  or entered manually. The SwitchBot integration is **not** needed.
  **Don't add the keypad to the core SwitchBot integration** (or disable that entry): the keypad accepts only one
  connection at a time, and the core integration keeps connecting while the keypad is awake – enrolment, keypad
  settings and relayed unlocks then fail or come late (#10).
- **Who unlocked** comes from the community ESPHome component
  [switchbot-keypad-bridge](https://github.com/pierluigizagaria/switchbot-keypad-bridge) by *pierluigizagaria*
  (not part of this repository). The keypad is linked to an ESP32 that impersonates a lock, reports every unlock
  with method and slot to Home Assistant and relays it to your real lock.

## Requirements

| | |
|---|---|
| Home Assistant | 2026.9 or newer (ships PySwitchbot with Keypad Vision support) |
| Keypad | SwitchBot Keypad Vision or Keypad Vision Pro, set up in the SwitchBot app (your SwitchBot account is used once to get the encryption key) |
| Bluetooth | a Bluetooth adapter or ESPHome Bluetooth proxy in range of the keypad |
| For "who unlocked" and approval | an ESP32 with the [switchbot-keypad-bridge](https://github.com/pierluigizagaria/switchbot-keypad-bridge) |

Enrolling and deleting works without the bridge, and so does *who unlocked* with the option *Detect unlocks without a
bridge* (see [below](#who-unlocked-without-a-bridge)). Rules and approval need the bridge.

## Installation

1. HACS → search for **SwitchBot Keypad Manager** → *Download*, restart Home Assistant.
   *Alternative* (before it is listed in HACS): HACS → ⋮ → *Custom repositories* →
   `https://github.com/Aggro600/SwitchBot-Keypad-Manager` (type *Integration*), then download it.
2. Restart Home Assistant.
3. *Settings → Devices & services → Add integration → SwitchBot Keypad Manager*:
   - **Keypad** – picked from the keypads Home Assistant's Bluetooth currently sees (touch the keypad to wake it),
   - **Keypad bridge** – the ESPHome device name of your bridge (can be changed later in the options),
   - **People in the selection** – `person` entities offered in the *Person* dropdown.

### Keypad bridge configuration

The integration listens to the bridge event `esphome.switchbot_keypad_unlock`. Add `bridge` with the device name so
several bridges can be told apart:

```yaml
switchbot_keypad_bridge:
  id: keypad_bridge
  on_unlock:
    - homeassistant.event:
        event: esphome.switchbot_keypad_unlock
        data:
          bridge: keypad-bridge          # = ESPHome device name
          method: !lambda 'return method;'
          index: !lambda 'return to_string(index);'
```

Enable *Allow the device to perform Home Assistant actions* in the ESPHome device options, otherwise the event is blocked.

**Last unlock stays *Unknown*?** Listen to `esphome.switchbot_keypad_unlock` under *Developer tools → Events* and unlock once.
No event: the option above is off. An event without `bridge`, or with a different name than the one chosen in the
integration's options: the integration ignores it – add or correct the `bridge:` line and flash the bridge again.

### Approval (optional)

Approval needs a bridge with the `approval:` option – proposed upstream in
[switchbot-keypad-bridge pull request #56](https://github.com/pierluigizagaria/switchbot-keypad-bridge/pull/56) (until it is
merged, use the branch `feat/home-assistant-approval` of [this fork](https://github.com/Aggro600/switchbot-keypad-bridge/tree/feat/home-assistant-approval)):

```yaml
api:
  actions:
    - action: approve_unlock          # method/index: a late answer never applies to another unlock
      variables:
        method: string
        index: int
      then:
        - lambda: 'id(keypad_bridge).approve(method, index);'
    - action: deny_unlock
      variables:
        method: string
        index: int
      then:
        - lambda: 'id(keypad_bridge).deny(method, index);'

switchbot_keypad_bridge:
  id: keypad_bridge
  approval:
    timeout: 2s        # no answer → fallback
    on_timeout: relay  # relay = open anyway (fallback), drop = stay locked
```

For the fallback policy add this action as well (needs the same bridge version):

```yaml
api:
  actions:
    - action: set_fallback
      variables:
        mode: int
        allow: string
      then:
        - lambda: 'id(keypad_bridge).set_fallback(mode, allow);'
```

Then switch on **Check unlocks** and set the rules. With the switch off the integration approves every unlock
immediately, so a bridge with `approval:` never waits for its timeout. (Up to 3.2.1 this switch was called *Approve
unlocks*; its entity ID stays the same.)

**Allow unlocks** is the master switch: off = the bridge refuses **every** keypad unlock, whatever the rules and
*Check unlocks* say – also while Home Assistant is unreachable (the fallback is set to *nobody* until it is switched
on again). Unlock events, *Last unlock* and the logbook keep working, so automations still see who tried. It needs a
bridge with `approval:`; without it the switch can't be turned off. Unlike the keypad setting *Disable keypad*, the
keypad itself keeps recognising faces and fingers.

### Bridge pause (optional)

If the bridge keeps the keypad connected, Home Assistant cannot reach it to read settings, enroll or delete
credentials. With this action the integration asks the bridge to let go of the keypad before every keypad action
and to take it back right afterwards (at the latest after 1 minute). While paused, unlocking with the keypad does
not work – usually only for a few seconds. Needs `pause_keypad()` in the bridge – branch
[`feat/keypad-pause`](https://github.com/Aggro600/switchbot-keypad-bridge/tree/feat/keypad-pause) of the fork (includes approval):

```yaml
api:
  actions:
    - action: keypad_pause            # seconds 0 = resume now
      variables:
        seconds: int
      then:
        - lambda: 'id(keypad_bridge).pause_keypad(seconds < 0 ? 0 : (uint32_t) seconds);'
```

Without this action nothing changes – the integration only uses it when the bridge offers it.

### Last keypad connection

The sensor *Last keypad connection* shows when the keypad last connected to the bridge (attribute `connected` =
link up right now). Useful to warn when the keypad hasn't come back for a long time. The keypad drops and re-opens the
link on its own now and then, so a short `connected: false` is normal. Needs `on_keypad_connection` in the bridge –
branch [`feat/keypad-pause`](https://github.com/Aggro600/switchbot-keypad-bridge/tree/feat/keypad-pause) of the fork:

```yaml
switchbot_keypad_bridge:
  on_keypad_connection:
    - homeassistant.event:
        event: esphome.switchbot_keypad_connection
        data:
          bridge: keypad-bridge          # = ESPHome device name
          connected: !lambda 'return connected ? "true" : "false";'
```

**Keep a key or another way in** – it is an access system. Tips for the bridge:

- Set `reboot_timeout: 0s` for `api:` and `wifi:` in the bridge YAML. ESPHome's default reboots the ESP32 after
  15 minutes without Home Assistant or Wi-Fi – the fallback should keep running instead.
- The keypad only connects while it is used and disconnects a few seconds later; "not connected" is normal.
- After re-linking a keypad, power-cycle it once. While Home Assistant is connected, the bridge waits for its
answer (typically a few milliseconds); without a connection it relays immediately, exactly as without approval.
The keypad always shows success – it does not wait for the lock.

## Entities

| Entity | Purpose |
|---|---|
| `sensor.…_last_unlock` | "Anna (right thumb) via Fingerprint · 08:15" – attributes `person`, `detail`, `kind`, `slot`, `allowed`, `unlocks_off` |
| `sensor.…_credentials` | number of entries – attributes `entries` (each with `label`, `rule`, `effective_rule`, `decision_now`, …), `list`, `on_keypad`, `unassigned`, `person_rules`, `unknown_rule`, `approval`, `unlocks_allowed` |
| `sensor.…_status` | what to do / result of the last action |
| `select.…_person`, `…_what`, `…_validity` | choices for enrolling |
| `select.…_entry` | entry to delete |
| `select.…_rule_for_the_person`, `…_rule_for_unknown_credentials` | approval rules |
| `select.…_rule_for_the_entry`, `time.…_time_window_from` / `…_until`, `select.…_time_window_days` (+ `…_2_…`, `…_3_…`) | rule and time window of the entry selected in *Entry* |
| `switch.…_approve_unlocks` | *Check unlocks*: rules on/off (ID from before the rename) |
| `switch.…_allow_unlocks` | *Allow unlocks*: off = no keypad unlock opens the door |
| `select.…_fallback_without_home_assistant`, `select.…_fallback_for_the_entry` | fallback policy: all / only allowed entries / nobody, and per entry |
| `text.…_new_person_optional` | optional: add a person by name |
| `sensor.…_battery`, `binary_sensor.…_charging` | battery level and charging, from the keypad's advertisements |
| `binary_sensor.…_lockout_alarm`, `…_tamper`, `…_duress_alarm`, `…_low_temperature`, `…_high_temperature` | keypad alarms |
| `event.…_doorbell` | doorbell button (event type `ring`) |
| `sensor.…_radar_trigger_level`, `…_radar_trigger_distance` (Vision Pro), `…_motion_trigger_level` (Vision), `…_bluetooth_signal` (disabled) | diagnostics |

The actions (enroll, update, delete, …) are **admin-only actions**, not buttons – see *Actions and event*. In a
dashboard use a button with `tap_action: perform-action` (see the dashboard examples).

Entity IDs follow your Home Assistant language.

### Dashboard (copy & paste)

The complete user management as **one card** – including a live box *“What happens with this credential?”* that explains the effective rule of the selected entry in plain words, and a rule table: *Dashboard → Edit → Add card → Manual*, paste
[docs/dashboard-card.en.yaml](docs/dashboard-card.en.yaml) (English UI) or
[docs/dashboard-card.de.yaml](docs/dashboard-card.de.yaml) (German UI) and replace the entity prefix
(`front_door` / `keypad_haustur`) with yours. A larger sections view is in [docs/dashboard.yaml](docs/dashboard.yaml).

## Keypad and lock settings

The keypad entry also gets **configuration entities** for the keypad itself:

| Entity | Values |
|---|---|
| Detection trigger | auto / manual / schedule |
| Schedules 1–3 | on/off, days (every day, Mon–Fri, weekend, a single day; other combinations from the app are shown as *custom*), from/until – local time (the keypad stores UTC) |
| Detection sensitivity | low / medium / high |
| Deactivation interval | 5–60 s |
| Fast unlock | off / always on / auto |
| Voice prompt volume, signal tone volume | mute / low / medium / high |
| Key tone, lock button, keypad disabled, tamper alarm | on / off – *keypad disabled* means nobody can unlock at the keypad |
| Voice language | English / German (other languages: set them in the app) |
| Backlight, brightness | off / auto / on, 1–5 |

**Lock Ultra / Lock Ultra Max:** *Add integration → SwitchBot Keypad Manager → Lock Ultra (Max) – settings*, pick the lock and get its key
(SwitchBot account or manual). Entities: motor speed, LED light, sound, auto-lock + delay, pause auto-lock, half lock,
button on the lock (on, single/double press, lock only / unlock only / lock-unlock), iBeacon, night mode with all its
options. The lock force (soft/standard/strong) is intentionally not offered – the lock must be re-calibrated after it.

Settings are read 3 min after start, every 12 h, after every change and with the *Read settings* button; the Bluetooth
connection is closed right after each read/write. The automatic reads make one short try and are skipped when the
device does not answer right away (e.g. a keypad busy with its bridge), so a shared Bluetooth adapter is not blocked.
To turn them off: *Settings → Devices & services → SwitchBot Keypad Manager → (keypad or lock) → Configure →
Read settings automatically*. Every setting was verified on hardware (Keypad Vision Pro, Lock Ultra, Lock Ultra Max:
change, read back, restore). A sections example with both is in [docs/dashboard.yaml](docs/dashboard.yaml)
(English UI); a German settings view is in [docs/settings-view.de.yaml](docs/settings-view.de.yaml).

## Keypad Touch (events only)

The [switchbot-keypad-bridge](https://github.com/pierluigizagaria/switchbot-keypad-bridge) also works with the
**Keypad Touch** and the older **Keypad**. Their commands for managing users are unknown, so for them the integration
offers an *events only* mode:

1. Set up the bridge for the Keypad Touch as described by its author.
2. *Add integration → SwitchBot Keypad Manager → Keypad Touch / Keypad – events via the bridge only*, pick the model,
   the bridge and the people. No key and no Bluetooth connection are needed.
3. Add PINs, fingerprints and NFC cards in the SwitchBot app as before.
4. Give the slots a person: unlock once and run *Assign last unlock*, or name a slot directly with
   `switchbot_keypad_manager.add_entry` (`kind`, `slot`, `person`, optional `what`) – e.g. PIN 0 = John.

Available: last-unlock sensor, logbook entry and event, person / entry / unknown rules with time windows, approval and
the bridge fallback. Not available: enrolling, deleting on the keypad, sync, keypad settings, battery and alarms.
*Delete* only removes the name from the list.

## Who unlocked, without a bridge

The keypad keeps a log of every attempt. With *Configure → Detect unlocks without a bridge* the integration reads it over
Bluetooth. *Last unlock*, the logbook, the device triggers and the event then work without extra hardware, and the pairing
of keypad and lock stays as it is.

- **Lock:** choose the lock the keypad opens, and the log is read as soon as it unlocks. The event follows some seconds
  after the door.
- **Interval:** rejected attempts, and unlocks while the lock was already open, have no such sign. The integration looks
  for them at most every 15 minutes. Shorter means sooner, but more battery; 0 switches it off.
- **From an automation:** `switchbot_keypad_manager.read_log` reads the log at any time and fires the events for
  everything since the last read, for example when somebody has been at the door for a minute.
- **With a bridge** the integration never reads the log on its own, even if the option is on: the bridge already reports
  the unlocks. `read_log` still works, but pauses the bridge (if its firmware has `keypad_pause`). Some keypads only
  reconnect to the bridge when a key is pressed, and until then it reports no unlocks.
- Home Assistant only learns about an unlock, it cannot prevent one. Rules and approval still need the bridge.
- Each read costs a little keypad battery, that is why it is off by default.
- Attempts that did not open fire `switchbot_keypad_manager_attempt`, for example a guest whose time limit is over.
- The last 200 records (time, kind, result, person) are kept in Home Assistant's storage.

## Actions and event

All actions are **administrator only** (a non-admin user gets *Unauthorized*). Pick the keypad with
`config_entry_id` or `entity_id` (any entity of the keypad, e.g. `sensor.front_door_status`) – not needed with one
keypad. Fields that are left out are taken from the keypad's selects (*Person*, *What*, *Validity*, *Entry*), so a
dashboard button needs no data besides the keypad.

- `switchbot_keypad_manager.enroll` – `person`, `what` (`thumb_right` … `little_left`, `face`, `palm_right`, `palm_left`,
  `pin_custom`, `nfc_card`), `validity` (`permanent`, `today`, `24h`, `1w`, `1m`, `once`) or your own
  period with `valid_from` / `valid_until`, `pin` (6–12 digits,
  required for `pin_custom`); returns the entry (never the PIN). A one-time PIN works for one unlock within
  its window: `once_today`, `once` (24 hours), `once_1w` or `once_1m`.
- `switchbot_keypad_manager.update` – `entry_id`, optional `person` and `what` (the kind stays the same). On an
  *Unknown – …* selection the person is marked and assigned on the next unlock of that kind.
- `switchbot_keypad_manager.set_validity` – new period for a credential enrolled with a time limit: `entry_id` and
  `validity` (`today`, `24h`, `1w`, `1m`) or `valid_from` / `valid_until`. A `valid_until` in the past switches the
  credential off without deleting it, a later call switches it on again. Returns the entry.
- `switchbot_keypad_manager.delete` – `entry_id` (from the `entries` attribute); deletes on the keypad and in the list.
- `switchbot_keypad_manager.assign_last` – assigns the last unknown unlock to `person` / `what`.
- `switchbot_keypad_manager.add_entry` – names a slot by hand: `kind` (`pin`, `nfc`, `fingerprint`, `face`, `palm`),
  `slot` (as reported by the bridge), `person`, optional `what`. List only, no keypad command (meant for the Keypad Touch).
- `switchbot_keypad_manager.read_log` – reads the keypad's log now and returns it (`time`, `kind`, `result`, `person`,
  `detail`, `keypad_slot`). Pauses a configured bridge, see [above](#who-unlocked-without-a-bridge).
- `switchbot_keypad_manager.sync`, `switchbot_keypad_manager.delete_all`, `switchbot_keypad_manager.cancel`

```yaml
# dashboard button
type: button
name: Enroll
icon: mdi:account-plus
tap_action:
  action: perform-action
  perform_action: switchbot_keypad_manager.enroll
  data:
    entity_id: sensor.front_door_status
```
- Event `switchbot_keypad_manager_unlocked` – `keypad`, `person`, `detail`, `kind`, `kind_text`, `slot`, `text`,
  `rule`, `decision` (`open`, `denied`, `event_only`), `allowed`, `time`, `source` (`bridge`, `log`).
- Event `switchbot_keypad_manager_attempt` (only from the keypad's log) – `keypad`, `person`, `detail`, `kind`,
  `kind_text`, `result` (`failed` = recognized, but the lock did not open, `unknown`, `expired`), `time`.

```yaml
triggers:
  - trigger: event
    event_type: switchbot_keypad_manager_unlocked
    event_data:
      person: Anna
      kind: fingerprint
      detail: thumb_right
```

**Device triggers** – easiest way in the automation editor: *Add trigger → Device → (your keypad)*:
*Unlocked (any credential)* or *Unlocked with a specific credential* (pick person + finger/face/… from a list),
each with an optional *Outcome* (any / opened / denied / automation only).

A credential with the rule *automation only* never opens the door (approval must be on) – use it as a "button":

```yaml
triggers:
  - trigger: event
    event_type: switchbot_keypad_manager_unlocked
    event_data:
      decision: event_only
      detail: index_left
```

More examples (one combined automation vs. one automation per case): [docs/examples.yaml](docs/examples.yaml).

## Good to know

- **PIN codes:** run the action *Enroll credential* (Developer tools → Actions, or a dashboard button that opens
  `/config/tools/action?service=switchbot_keypad_manager.enroll`) with *What* = *PIN code* and the 6–12 digits in
  *PIN*. The PIN goes straight to the keypad – it is **never stored**, shown, logged or returned.
- Credentials enrolled here are **not known to the SwitchBot app** (it keeps names in your SwitchBot account);
  names live in Home Assistant.
- **The keypad cannot list its credentials** (the list in the SwitchBot app lives in the SwitchBot cloud). Unknown
  credentials are therefore only known as a count; deleting one tries the keypad slots one by one until the count drops
  (PIN/card up to about a minute). Slots of known entries are never touched. The SwitchBot app may still show deleted ones.
- **Verified on hardware** (Keypad Vision Pro): enroll, unlock report and delete for PIN, NFC card, fingerprint, face
  and left/right palm – each checked against the keypad's own count.
- **Time limits** are checked by the keypad with its own clock. The integration sets that clock whenever it writes a
  time limit, otherwise a wrong clock makes the keypad reject a valid credential.
- **NFC card:** hold the card to the keypad **within about 5 s** after *Enroll* – the keypad only listens that long.
- **Never delete an empty NFC slot by hand** (e.g. with your own raw commands): the keypad still counts its card
  counter down; below zero it reports 255 cards and refuses every new card until it is removed from and re-added to
  the SwitchBot app. The integration checks that a slot holds a card before it deletes it.
- **Upgrading from 1.x:** the integration asks once to re-authenticate (pick the keypad, get the key) – approval and
  unlock events keep working meanwhile. After the keypad is removed and re-added in the SwitchBot app it gets a new
  key; the integration then asks again.
- After the bridge restarts, some keypads stop talking to it until they are power-cycled once.
- SwitchBot may change the protocol with a firmware update.
- Face and palm recognition re-arm about 20 s after an unlock.
- Fingerprints need all captures until the keypad itself reports done; the integration waits for that and
  checks the keypad count afterwards.
- Too many failed attempts lock the keypad for a while (lockout alarm in the SwitchBot integration).
- Keypad slots and reported indexes differ (fingerprints are stored from slot 10, the bridge reports slot − 10);
  the integration stores both.

## Disclaimer

Not affiliated with SwitchBot / Wonderlabs. The protocol was observed from the official app's behaviour for
interoperability. Use at your own risk – this controls access to your home; keep a physical key or another way in.

## License

MIT – see [LICENSE](LICENSE).
