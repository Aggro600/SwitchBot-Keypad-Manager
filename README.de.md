# SwitchBot Keypad Manager

**Die Benutzer eines SwitchBot Keypad Vision / Vision Pro direkt aus Home Assistant verwalten** – Fingerabdrücke,
Gesichter, Handflächen, PIN-Codes und NFC-Karten anlernen und löschen, sehen *wer* *wie* entsperrt hat, und auf Wunsch
**jedes Entsperren am Keypad von Home Assistant freigeben oder ablehnen** lassen – mit Notweg, wenn Home Assistant
nicht erreichbar ist.

[English](README.md)

## Was es kann

- **Anlernen am Keypad aus Home Assistant:** Person und *Was* wählen (10 Finger, Gesicht, Handfläche rechts/links, PIN-Code,
  NFC-Karte), Aktion *Zugang anlernen* ausführen, ans Keypad gehen. Platz und Name werden automatisch gespeichert.
- **Löschen – immer im Keypad *und* in der Liste:** auch Zugänge, die nicht hier angelernt wurden. Unbekannte stehen in
  der Auswahl als *Unbekannt – Gesicht 1*, *Unbekannt – PIN-Code 1* …; die Integration sucht den Platz im Keypad
  selbst (das Keypad meldet beim Löschen die Restanzahl). **Alles löschen** leert Keypad und Liste.
- **Ändern:** falsche Person oder falscher Finger? Eintrag wählen (Person und Finger werden vorbelegt), umstellen, *Zugang ändern*.
- **Nur für Administratoren:** alles, was Zugänge im Keypad ändert, sind Admin-Aktionen (anlernen, ändern, löschen,
  alles löschen, zuordnen, abgleichen, abbrechen). Ein Gäste-Dashboard kommt an die Tür nicht heran. PIN-Codes gehen nur
  an die Aktion und werden nirgends gespeichert, angezeigt, protokolliert oder zurückgegeben.
- **Befristung** für alle Arten von Zugängen (heute, 24 Stunden, 1 Woche, 1 Monat oder eigener Zeitraum), auch nachträglich änderbar ohne neues Anlernen, und einmalige PINs (gelten für eine Entsperrung innerhalb von heute, 24 Stunden, 1 Woche oder 1 Monat).
- **Wer hat wie entsperrt:** „Anna (Daumen rechts) per Fingerabdruck · 08:15“ als Sensor, im Logbuch und als Ereignis
  für Automationen.
- **Freigabe mit Notweg (optional):** pro Person *Immer*, *Gesperrt*, *Nur Automation*, *Nur 6–22 Uhr*, *Nur werktags 7–19 Uhr*,
  *Nur wenn jemand zu Hause ist* – und **pro Zugang** (geht vor der Person): *Immer öffnen*, *Gesperrt*,
  *Nur Automation* (öffnet nie, löst nur Automationen aus), *Zeitfenster* (bis zu 3 pro Zugang, je Von/Bis + Alle Tage/Werktags/Wochenende/einzelner Tag; geöffnet wird, wenn eines passt),
  *Nur wenn jemand zu Hause ist*. Ist Home Assistant nicht verbunden oder antwortet nicht binnen 2 s, öffnet die
  Bridge nach deiner Wahl: alle erkannten Zugänge, nur für den Notweg erlaubte Einträge oder keiner (dann bleibt die
  Tür ohne Home Assistant zu). Die Notweg-Regel ist in der Bridge gespeichert.
- **Abgleich:** vergleicht die Anzahl im Keypad mit der Liste und zeigt Zugänge ohne Namen (z. B. aus der
  SwitchBot-App). Zuordnen: einmal damit entsperren, *Letzte Entsperrung zuordnen*. Für unbekannte Zugänge gibt es
  eine eigene Regel (auch *Nur Automation*) – z. B. „jedes Entsperren startet nur mein Tür-Skript“.
- **Keypad-Zustand:** Batterie, Ladestatus, Aussperr-/Manipulations-/Notfallalarm, niedrige/hohe Temperatur,
  Türklingel-Ereignis und Radar-Werte – aus den Bluetooth-Werbedaten des Keypads (ohne Verbindung, ohne SwitchBot-Integration).
- **Keypad-Einstellungen:** Erkennungsauslöser und -empfindlichkeit, bis zu 3 Zeitpläne (an/aus, Tage, von/bis), Deaktivierungsintervall, Fast Unlock,
  Lautstärke Sprachansage und Signaltöne, Sprache der Ansage, Demontagealarm, Tastenton, Hintergrundbeleuchtung und Helligkeit, Verriegelungstaste,
  Keypad deaktivieren – wie in der SwitchBot-App.
- **Lock-Ultra-/Lock-Ultra-Max-Einstellungen** (Schloss als zweiten Eintrag hinzufügen): Motorgeschwindigkeit (schnell/normal/leise),
  LED, Ton, automatisch verriegeln + Zeit, pausieren, halb verriegeln, Taste am Schloss (Drücken, Aktion), iBeacon und
  der komplette **Nachtmodus** (von/bis, Geschwindigkeit, Ton, bei Beginn verriegeln, ganz/halb, Auto-Verriegeln,
  Auto-Entriegeln). Die Schlosskraft fehlt absichtlich (danach müsste neu kalibriert werden). Gelesen wird 3 min nach dem Start,
  alle 12 h, nach jeder Änderung und per Knopf (das automatische Lesen macht nur einen kurzen Versuch und lässt aus,
  wenn das Gerät belegt ist; abschaltbar unter *Konfigurieren → Einstellungen automatisch lesen*); alles an echter Hardware geprüft. Fertige Ansicht zum Kopieren:
  [docs/settings-view.de.yaml](docs/settings-view.de.yaml) (Keypad-Einstellungen mit Zeitplänen + Schloss-Einstellungen).
- **Nur Auswahl:** alles über Auswahllisten und Aktions-Knöpfe; Freitext nur optional (neue Person).
- Mehrere Keypads: Integration je Keypad einmal hinzufügen.
- **Keypad Touch / Keypad (nur Ereignisse):** Keypads, die die Bridge unterstützt, deren Benutzerverwaltung aber unbekannt
  ist, lassen sich ohne Schlüssel und ohne Bluetooth-Verbindung hinzufügen. Zugänge legst du weiter in der SwitchBot-App an,
  in Home Assistant gibst du den Plätzen Namen – dann funktionieren *Zuletzt entsperrt*, Regeln und Freigabe.
  Siehe [Keypad Touch](#keypad-touch-nur-ereignisse).

## Voraussetzungen

- Home Assistant 2026.9 oder neuer
- SwitchBot Keypad Vision oder Vision Pro (in der SwitchBot-App eingerichtet) und ein Bluetooth-Adapter oder
  ESPHome-Bluetooth-Proxy in Reichweite. Die Integration hat eine **eigene Verbindung** (PySwitchbot über das Bluetooth
  von Home Assistant); der Schlüssel wird bei der Einrichtung einmal mit dem SwitchBot-Konto geholt (nicht gespeichert)
  oder von Hand eingegeben. Die SwitchBot-Integration wird **nicht** gebraucht.
- Für „wer hat entsperrt“ und die Freigabe: ein ESP32 mit der
  [switchbot-keypad-bridge](https://github.com/pierluigizagaria/switchbot-keypad-bridge) (nicht Teil dieses Repositorys)

## Einrichten

1. HACS → nach **SwitchBot Keypad Manager** suchen → *Herunterladen*.
   *Alternativ* (solange es noch nicht in HACS gelistet ist): HACS → ⋮ → *Benutzerdefinierte Repositories* →
   `https://github.com/Aggro600/SwitchBot-Keypad-Manager` (Integration), dann herunterladen.
2. Home Assistant neu starten.
3. *Einstellungen → Geräte & Dienste → Integration hinzufügen → SwitchBot Keypad Manager*: Keypad (aus der
   Bluetooth-Liste – Keypad antippen, damit es sendet), Keypad-Bridge (ESPHome-Gerätename) und Personen wählen,
   danach den Schlüssel *mit SwitchBot-Konto* holen oder von Hand eingeben.

Die Bridge-Konfiguration (Ereignis mit `bridge`, Freigabe mit `approval:` und den Aktionen `approve_unlock` /
`deny_unlock`) steht im [englischen README](README.md#keypad-bridge-configuration). Die Freigabe ist beim Bridge-Autor als [Pull Request #56](https://github.com/pierluigizagaria/switchbot-keypad-bridge/pull/56) eingereicht; bis zur Übernahme den Zweig `feat/home-assistant-approval` aus [diesem Fork](https://github.com/Aggro600/switchbot-keypad-bridge/tree/feat/home-assistant-approval) verwenden. In den ESPHome-Optionen der Bridge
*„Dem Gerät erlauben, Home-Assistant-Aktionen auszuführen“* einschalten.

Zwei Schalter je Keypad:

- **Entsperrungen prüfen** (bis 3.2.1 *Entsperren freigeben*, die Entitäts-ID bleibt): an = die Regeln entscheiden über
  jedes Entsperren; aus = jedes erkannte Entsperren wird sofort freigegeben.
- **Entsperren erlaubt**: aus = die Bridge lehnt **jedes** Entsperren am Keypad ab, egal was die Regeln sagen – auch wenn
  Home Assistant nicht erreichbar ist (Notweg steht dann auf *niemand*). Meldungen, *Zuletzt entsperrt* und Logbuch
  laufen weiter. Braucht eine Bridge mit `approval:`, sonst lässt sich der Schalter nicht ausschalten. Anders als die
  Keypad-Einstellung *Keypad deaktivieren* erkennt das Keypad weiter Gesichter und Finger.

## Keypad Touch (nur Ereignisse)

Die [switchbot-keypad-bridge](https://github.com/pierluigizagaria/switchbot-keypad-bridge) läuft auch mit dem
**Keypad Touch** und dem älteren **Keypad**. Deren Befehle zur Benutzerverwaltung sind unbekannt, deshalb gibt es für sie
den Modus *nur Ereignisse*:

1. Die Bridge für das Keypad Touch einrichten, wie vom Autor beschrieben.
2. *Integration hinzufügen → SwitchBot Keypad Manager → Keypad Touch / Keypad – nur Ereignisse über die Bridge*, Modell,
   Bridge und Personen wählen. Kein Schlüssel und keine Bluetooth-Verbindung nötig.
3. PINs, Finger und NFC-Karten wie bisher in der SwitchBot-App anlegen.
4. Den Plätzen Personen geben: einmal entsperren und *Letzte Entsperrung zuordnen*, oder einen Platz direkt benennen mit
   `switchbot_keypad_manager.add_entry` (`kind`, `slot`, `person`, optional `what`) – z. B. PIN 0 = Max.

Verfügbar: Sensor *Zuletzt entsperrt*, Logbuch und Ereignis, Regeln für Person / Eintrag / Unbekannte mit Zeitfenstern,
Freigabe und Notweg der Bridge. Nicht verfügbar: Anlernen, Löschen im Keypad, Abgleich, Keypad-Einstellungen, Batterie
und Alarme. *Löschen* entfernt nur den Namen aus der Liste.

## Gut zu wissen

- **Aktionen statt Knöpfe:** `switchbot_keypad_manager.enroll`, `update`, `set_validity` (Zeitraum ändern),
  `delete`, `assign_last`, `add_entry` (Platz benennen), `sync`, `read_log` (Protokoll lesen),
  `delete_all`, `cancel` – nur für Administratoren. Keypad über `config_entry_id` oder `entity_id` (eine beliebige
  Entität des Keypads, z. B. `sensor.keypad_haustur_status`); weggelassene Felder kommen aus den Auswahlen
  (*Person*, *Was*, *Gültigkeit*, *Eintrag*). Im Dashboard: Knopf mit `tap_action: perform-action`
  (fertige Karte: [docs/dashboard-card.de.yaml](docs/dashboard-card.de.yaml)).
- **PIN-Codes:** Aktion *Zugang anlernen* (Entwicklerwerkzeuge → Aktionen, oder ein Dashboard-Knopf auf
  `/config/tools/action?service=switchbot_keypad_manager.enroll`) mit *Was* = *PIN-Code* und den 6–12 Ziffern im Feld
  *PIN*. Der PIN geht direkt ans Keypad und wird **nirgends gespeichert**, angezeigt oder zurückgegeben.
- Was hier angelernt wird, kennt die **SwitchBot-App** nicht; die Namen liegen in Home Assistant.
- **An echter Hardware geprüft** (Keypad Vision Pro): Anlernen, Entsperr-Meldung und Löschen für PIN, NFC-Karte,
  Finger, Gesicht und Handfläche rechts/links – jeweils mit der Zählung im Keypad.
- **Wer hat entsperrt, ohne Bridge:** Das Keypad führt selbst Protokoll. Mit *Konfigurieren → Entsperrungen ohne Bridge
  erkennen* liest die Integration es per Bluetooth. *Zuletzt entsperrt*, Logbuch, Geräte-Auslöser und Ereignis gehen dann
  ohne Zusatzgerät. Ist das *Schloss* ausgewählt, wird gelesen, sobald es aufsperrt. Abgelehnte Versuche und
  Entsperrungen bei schon offenem Schloss findet die Integration über das *Intervall* (höchstens alle 15 Minuten; kürzer
  heißt schneller, aber mehr Akku; 0 = aus). Automationen können mit `read_log` jederzeit selbst auslesen, zum Beispiel
  wenn jemand eine Minute vor der Tür steht. Ist eine Bridge eingetragen, liest die Integration nie von selbst, denn die
  Bridge meldet die Entsperrungen schon. `read_log` geht trotzdem, pausiert aber die Bridge (wenn ihre Firmware
  `keypad_pause` hat). Manche Keypads verbinden sich erst beim nächsten Tastendruck wieder mit ihr, bis dahin meldet sie
  keine Entsperrungen. Regeln und Freigabe brauchen weiterhin die Bridge. Jedes Auslesen kostet
  etwas Akku, deshalb ist die Option anfangs aus. Versuche, die nicht öffnen, lösen `switchbot_keypad_manager_attempt`
  aus. Die letzten 200 Einträge (Zeit, Art, Ergebnis, Person) bleiben in Home Assistant gespeichert.
- **Befristungen** prüft das Keypad mit seiner eigenen Uhr. Die Integration stellt sie jedes Mal, wenn sie einen
  Zeitraum überträgt. Geht die Uhr falsch, lehnt das Keypad sonst auch gültige Zugänge ab.
- **NFC-Karte:** nach *Anlernen* die Karte **innerhalb von ca. 5 s** ans Keypad halten – länger wartet es nicht.
- **Nie einen leeren NFC-Platz selbst löschen** (z. B. mit eigenen Roh-Befehlen): das Keypad zählt seinen Kartenzähler
  trotzdem herunter; unter 0 meldet es 255 Karten und nimmt keine neue mehr an, bis es in der SwitchBot-App entfernt und
  neu hinzugefügt wird. Die Integration prüft vor jedem Löschen, ob auf dem Platz wirklich eine Karte liegt.
- **Update von 1.x:** einmal neu authentifizieren (Keypad wählen, Schlüssel holen) – Freigabe und Meldungen laufen
  währenddessen weiter. Nach Entfernen/Neu-Hinzufügen in der SwitchBot-App hat das Keypad einen neuen Schlüssel; dann
  fragt die Integration erneut.
- **Schlüssel oder anderen Zugang behalten** – es ist eine Zutrittsanlage.
- In der Bridge-YAML bei `api:` und `wifi:` `reboot_timeout: 0s` setzen: ESPHome startet sonst nach 15 Minuten ohne
  Home Assistant oder WLAN neu – der Notweg soll aber weiterlaufen.
- Das Keypad verbindet sich nur beim Benutzen und trennt nach ein paar Sekunden wieder; „nicht verbunden“ ist normal.
- **Bridge-Pause (optional):** Hält die Bridge das Keypad dauerhaft verbunden, kommt Home Assistant nicht mehr ans
  Keypad (Einstellungen lesen, anlernen, löschen). Hat die Bridge die Aktion `keypad_pause` (Branch
  [`feat/keypad-pause`](https://github.com/Aggro600/switchbot-keypad-bridge/tree/feat/keypad-pause) des Forks, YAML im
  englischen README), gibt sie das Keypad vor jeder dieser Aktionen frei und nimmt es danach sofort zurück (spätestens
  nach 1 Minute). Währenddessen öffnet das Keypad nicht – meist nur ein paar Sekunden.
- Nach dem Neukoppeln das Keypad einmal stromlos machen.
- Finger so oft auflegen, bis das Keypad selbst fertig meldet; die Integration prüft danach die Zählung im Keypad.
- Zu viele Fehlversuche sperren das Keypad eine Weile (Aussperr-Alarm der SwitchBot-Integration).
- Das Keypad kann seine Zugänge nicht auflisten (die Liste der SwitchBot-App liegt in der SwitchBot-Cloud). Unbekannte
  Zugänge sieht man daher nur als Anzahl; beim Löschen werden die Plätze der Reihe nach probiert (PIN/Karte bis ca. 1 Minute).
  Plätze bekannter Einträge werden dabei nie angefasst. Die SwitchBot-App zeigt gelöschte Zugänge evtl. noch an.
- Die Keypad-Bridge lässt sich nachträglich in den Optionen der Integration ändern (z. B. nach dem Umbenennen).
- Ein Firmware-Update von SwitchBot kann das Protokoll ändern.

**Automationen ohne Tippen:** *Auslöser hinzufügen → Gerät → (dein Keypad)* → *Entsperrt (beliebiger Zugang)* oder
*Entsperrt mit bestimmtem Zugang* (Person + Finger/Gesicht/… aus einer Liste), jeweils mit *Ergebnis* (beliebig /
geöffnet / abgelehnt / nur Automation).

**Dashboard zum Kopieren:** die ganze Benutzerverwaltung als **eine Karte** (mit Live-Erklärung *„Was passiert bei diesem Zugang?“* für den gewählten Eintrag und Regel-Tabelle) – *Dashboard → Bearbeiten → Karte hinzufügen →
Manuell*, [docs/dashboard-card.de.yaml](docs/dashboard-card.de.yaml) einfügen und das Präfix `keypad_haustur` durch das eigene
ersetzen (Anfang der Entitäts-IDs, z. B. `sensor.keypad_wohnungstur_zuletzt_entsperrt` → `keypad_wohnungstur`).

Beispiel-Automationen: [docs/examples.yaml](docs/examples.yaml) · großes Dashboard: [docs/dashboard.yaml](docs/dashboard.yaml) ·
Protokoll: [docs/PROTOCOL.md](docs/PROTOCOL.md)

Kein offizielles Produkt von SwitchBot. Nutzung auf eigene Gefahr – es geht um den Zugang zur Wohnung; einen
Schlüssel oder anderen Zugang behalten.
