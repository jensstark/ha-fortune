# Fortune für Home Assistant

*[English](README.md) · Deutsch · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md)*

Das klassische Unix-Programm **fortune(6)** als Home-Assistant-Integration, mit
den vollständigen englischen Spruch-Datenbanken von
[fortune-mod](https://github.com/shlomif/fortune-mod).

- 45 Datenbanken mit 16.299 Sprüchen (art, computers, startrek, pratchett,
  rules-of-acquisition, zippy …)
- 26 anstößige Datenbanken mit 6.392 Sprüchen in `off/`, wie im Original
  ROT13-kodiert gespeichert und nur mit `-a` oder `-o` im Spiel
- alle Optionen der Manpage: `-a -c -e -f -i -l -m -n -s -w` und
  `[n%] datei/verzeichnis/all`, dazu `-o` aus fortune-mod
- eigene Datenbanken im klassischen strfile-Format
- Benutzeroberfläche auf Englisch, Französisch, Italienisch, Deutsch und
  Spanisch, passend zur Sprache deines Home Assistant

## Was die Integration anlegt

| Gerät | Entität | Inhalt |
|---|---|---|
| je **Profil** | `sensor.<profil>_spruch` | der aktuelle Spruch (Zustand: eine Zeile, höchstens 255 Zeichen, am Wortende mit `…` gekürzt) |
| | Attribute | `text` (vollständig), `truncated` (Zustand wurde gekürzt), `file`, `length`, `offensive`, `wait_seconds`, `formatted` (mit `-c` samt Dateiname) |
| | `button.<profil>_neuer_gluckskeks` | zieht sofort einen neuen Spruch |
| | `select.<profil>_listen` | *Standard*, *Alle Listen (-a)* oder *Nur anstößige (-o)* für das Profil (Konfiguration) |
| | `sensor.<profil>_spruchdatei` | Datei des aktuellen Spruchs (standardmäßig deaktiviert) |
| **Fortune-Datenbanken** | `sensor.fortune_datenbanken_datenbanken` | Zahl der Datenbanken (Diagnose) |
| | `sensor.fortune_datenbanken_spruche` | Zahl aller Sprüche (Diagnose) |
| | `sensor.fortune_datenbanken_anstossige_spruche` | Zahl der anstößigen Sprüche (Diagnose, standardmäßig deaktiviert) |

Die Entitäts-IDs richten sich nach der Sprache deines Home Assistant.

Ein **Profil** ist eine gespeicherte fortune-Kommandozeile, zum Beispiel
„Star Trek, nur kurze Sprüche, stündlich“. Du kannst beliebig viele anlegen;
jedes wird ein eigenes Gerät.

## Installation

Voraussetzung: Home Assistant 2026.3 oder neuer.

### Marketplace (empfohlen)

Mit einem Klick:

[![Fortune im Marketplace deines Home Assistant öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=jensstark&repository=ha-fortune&category=integration)

Der Knopf öffnet Fortune im Marketplace deines eigenen Home Assistant (über
my.home-assistant.io; deine Adresse bleibt in deinem Browser). **Herunterladen**
wählen, danach Home Assistant neu starten. Ohne Knopf:

1. **Einstellungen → Marketplace → ⋮ → Aus Link hinzufügen**,
   `https://github.com/jensstark/ha-fortune` eingeben, Typ *Integration*.
   (Sobald das Repository im Standardkatalog ist, einfach nach *Fortune* suchen.)
2. *Fortune* installieren und Home Assistant neu starten.

### Von Hand

1. `custom_components/fortune` nach `/config/custom_components/fortune`
   kopieren (File-Editor, Samba, SSH …).
2. Home Assistant neu starten.

### Einrichten

[![Fortune in deinem Home Assistant einrichten](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=fortune)

1. Oder: **Einstellungen → Geräte & Dienste → Integration hinzufügen → Fortune**.
2. Den Ordner für eigene Datenbanken bestätigen. Fortune legt ein erstes Profil
   „Fortune“ an, das stündlich aus allen harmlosen Datenbanken zieht.

| Parameter | Bedeutung |
|---|---|
| Ordner für eigene Datenbanken | relativ zu `/config` oder absolut, Standard `fortune`. Wird angelegt, ebenso `off/` darin. Später über **Neu konfigurieren** änderbar. |

## Profile

**Fortune → Fortune-Profil hinzufügen**, ändern über das Zahnrad am Profil.

| Feld | fortune | Bedeutung |
|---|---|---|
| Name | | Name von Profil und Gerät |
| Datenbanken | `datei …` | Mehrfachauswahl der harmlosen Datenbanken mit Spruchzahl, auch eigene; gewichtet nach Größe (mit `-e` gleich) |
| Anstößige Datenbanken | `off/datei …` | Mehrfachauswahl der anstößigen Datenbanken aus `off/`; zusammen mit der Liste oben und unabhängig von „Listen“ verwendet |
| Schnellauswahl | | *Alle harmlosen*, *Alle anstößigen*, *Alle* oder *Keine auswählen*; nach dem Bestätigen erscheint das Formular wieder mit gefüllten Listen, die du anpassen kannst |
| Prozente festlegen | `[n%] datei …` | öffnet eine zweite Seite mit einem Prozentfeld je ausgewählter Datenbank; leere Felder teilen sich den Rest. Dort gibt es auch „Weitere Quellen“ für Verzeichnisse oder `all` wie auf der Kommandozeile. Ohne Prozente werden alle ausgewählten Datenbanken nach Größe gewichtet; sind beide Listen leer, gelten alle Standard-Datenbanken. |
| Listen | `-a` / `-o` | Auswahlliste: *Standard* (nur harmlose), *Alle Listen* (`-a`: harmlose und anstößige; ein Name wie `art` nimmt `art` und `off/art` zusammen) oder *Nur anstößige* (`-o`: nur `off/`) |
| Gleich große Dateien | `-e` | jede Datei gleich wahrscheinlich statt nach Spruchzahl |
| Länge | `-s` / `-l` | nur kurze, nur lange oder beliebige |
| Grenze kurz/lang | `-n` | Standard 160 Zeichen |
| Höchstens 255 Zeichen | `-s -n 255` | nur Sprüche, die vollständig in den Sensorzustand passen, damit nichts abgeschnitten wird; eine kleinere Grenze oben gilt weiter; nicht zusammen mit „nur lange“ |
| Spruchdatei anzeigen | `-c` | `formatted` beginnt mit `(datei)` und `%` |
| Ziehintervall | | Minuten; 0 = nur per Taste, `homeassistant.update_entity` oder Aktion |
| Tägliche Ziehzeit | | optional: zusätzlich jeden Tag zu dieser Uhrzeit ziehen, z. B. ein Spruch des Tages um 07:00; mit Intervall 0 nur dann |
| Keine Wiederholungen | | die letzten N Sprüche (Standard 20) werden nicht erneut gezogen; 0 = aus. Nur im Speicher, ein Neustart vergisst sie; bei sehr wenigen passenden Sprüchen ist eine Wiederholung trotzdem möglich |

Die Listenwahl gibt es zusätzlich als Auswahlliste am Profil-Gerät. Ändern
speichert das Profil und zieht sofort neu. Es kann nur `-a` oder `-o` aktiv
sein; Profile aus Version 1.1 mit beidem verhalten sich wie `-a`, wie bei
fortune-mod.

Die Prozentregeln entsprechen der Manpage: Angaben ohne Prozent teilen sich den
Rest nach Größe (mit `-e` gleichmäßig). Eine Summe über 100 %, unter 100 % ohne
Quelle für den Rest oder 100 % mit weiteren Quellen ohne Prozent wird abgelehnt.

### Profil-Karte

Bequemer als der Dialog: die Karte **Fortune profile** auf ein Dashboard legen
(Dashboard bearbeiten → Karte hinzufügen → *Fortune profile*, oder in YAML):

```yaml
type: custom:fortune-profile-card
profile: Star Trek   # optional: nur dieses Profil (Name oder ID)
```

Oben verwaltet sie die Profile: mit den Chips wechseln, *+ Neues Profil*, im Feld *Name* umbenennen, *Kopieren* und *Profil löschen* (zweimal klicken). Darunter die Datenbanken als Chips in zwei Gruppen (harmlos und anstößig), je
mit *Alle* und *Keine*. *Anteile* klappt für jede ausgewählte Datenbank ein
Prozentfeld auf; unter *Einstellungen* stehen Listen, Länge, keine
Wiederholungen, Intervall, tägliche Zeit, die Schalter und freie Quellen. Jede Änderung wird mit einem
Probezug geprüft und sofort gespeichert (*Gespeichert* oben rechts); eine
ungültige Einstellung erscheint rot und wird nicht gespeichert. Die Karte
gehört zur Integration und lädt sich selbst; nach einem Update den Browser
einmal neu laden. Nur Administratoren können sie benutzen. Der Einstellungsdialog
funktioniert weiterhin; beide ändern dasselbe Profil.

## Aktionen

Alle Aktionen liefern ihr Ergebnis als Antwort (`response_variable`).
`config_entry_id` darf fehlen; es gibt nur eine Fortune-Konfiguration.

| Aktion | entspricht | Antwort |
|---|---|---|
| `fortune.get` | `fortune [-a] [-o] [-c] [-e] [-s\|-l] [-n] [-w] [quellen]` | `text`, `file`, `length`, `offensive`, `wait_seconds`, `formatted`. Mit `wait: true` wartet die Aktion vor der Rückgabe `wait_seconds` (Länge/20, mindestens 6 s). |
| `fortune.search` | `fortune -m muster [-i]` | `total`, `returned`, `truncated`, `matches` (Datei und Text), `database` (gültige fortune-Datei; mit `show_file` stehen die Dateinamen in Klammern davor, wie bei umgeleitetem stderr) |
| `fortune.list_files` | `fortune -f` | `files` (Name, Prozent, Sprüche, Tiefe, Typ) und `text` |
| `fortune.strfile` | `strfile [-x] datei` | legt die `.dat` einer eigenen Datenbank an |

`fortune.search` nimmt einfache reguläre Ausdrücke wie `grep`: `\(…\)`,
`\{n,m\}`, `\|`, `\<wort\>`, `[[:digit:]]`. Gesucht wird in den Sprüchen, die die
übrigen Optionen auswählen, also mit `-s`, `-l`, `-a` und `-o`.

## Eigene Datenbanken

Eine Datenbank ist eine einfache Textdatei mit einem `.dat`-Index daneben,
genau wie in `/usr/share/games/fortunes` unter Linux. Eigene Datenbanken liegen
im Ordner, der bei der Einrichtung gewählt wurde (Standard `fortune`, also
`/config/fortune/`); anstößige gehören in dessen Unterordner `off/`
(`/config/fortune/off/`). Beide Ordner legt die Integration selbst an.

### 1. Textdatei schreiben oder besorgen

- Reiner Text in **UTF-8**, ein Spruch nach dem anderen, getrennt durch Zeilen,
  die nur `%` enthalten. Der Dateiname ohne Endung ist der Datenbankname:

  ```
  Wer A sagt, muss nicht B sagen. Er kann auch erkennen, dass A falsch war.
  		-- Bertolt Brecht
  %
  Moin!
  ```

- Zeilenumbrüche und Einrückungen bleiben genau so erhalten.
  Windows-Zeilenenden (CRLF) sind kein Problem.
- Vorhandene Datenbanken gehen auch: von einem Linux-Rechner kopieren
  (`/usr/share/games/fortunes/`, zum Beispiel aus den Debian-Paketen
  `fortunes-de`, `fortunes-fr` …) oder aus den fortune-mod-Quellen.

### 2. In Home Assistant kopieren

Jeder Weg in den Konfigurationsordner funktioniert:

| Weg | Ziel |
|---|---|
| App „Samba share“ | `\\homeassistant\config\fortune\` (Windows) oder `smb://homeassistant/config/fortune/` |
| App „File editor“ oder „Studio Code Server“ | `/config/fortune/` (Datei hochladen) |
| SSH / App „Terminal“ | `/config/fortune/` (`scp meine-sprueche root@homeassistant:/config/fortune/`) |

Anstößige Datenbanken stattdessen nach `off/`.

### 3. Index anlegen

Die Aktion `fortune.strfile` einmal je Datei ausführen, zum Beispiel unter
**Entwicklerwerkzeuge → Aktionen** im YAML-Modus:

```yaml
action: fortune.strfile
data:
  file: meine-sprueche
```

Für eine Datei in `off/` `file: off/meine-sprueche` angeben; `rotated: true`
dazu, wenn der Text ROT13-kodiert ist wie die anstößigen fortune-mod-
Datenbanken. Die Aktion antwortet mit der Zahl der Sprüche sowie der längsten
und kürzesten Länge und lädt die Datenbank sofort.

Hast du eine Datenbank **samt ihrer `.dat`-Datei** von Linux kopiert und den
Text nicht verändert, entfällt dieser Schritt: dann stattdessen die
Integration neu laden (**Einstellungen → Geräte & Dienste → Fortune → ⋮ →
Neu laden**), weil Datenbanken beim Laden der Integration gelesen werden.

### 4. Benutzen

Die Datenbank steht als Quelle `meine-sprueche` bereit, erscheint in der
Datenbankliste der Profile und gehört zu „allen Datenbanken“. Eigene Dateien
haben Vorrang vor gleichnamigen mitgelieferten. `fortune.list_files` listet
alle Datenbanken mit ihrer Spruchzahl – so siehst du, ob deine dabei ist.

Wie in der Manpage: **Löschst du die `.dat`, wird die Datenbank ignoriert**,
der Text bleibt. **Nach jeder Änderung an einer Textdatei `fortune.strfile`
erneut aufrufen**; ein veralteter Index schneidet Sprüche an falschen Stellen.

## Blueprint: Spruch als Benachrichtigung

[![Blueprint in deinen Home Assistant importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fjensstark%2Fha-fortune%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffortune%2Ffortune_notification.yaml)

Der Blueprint schickt einen Spruch als Benachrichtigung – standardmäßig jeden
Morgen um 07:00 oder bei einem beliebigen Auslöser, zum Beispiel wenn jemand
nach Hause kommt. In der Benachrichtigungs-Aktion ist `{{ fortune }}` der Text
und `{{ fortune_file }}` seine Datenbank. Eingaben: wann, Benachrichtigungs-
Aktion, Listen, Quellen und „Short fortunes only“ (standardmäßig an, damit der
Spruch aufs Handy oder die Uhr passt). Der Blueprint selbst ist englisch
beschriftet.

Ohne Knopf: **Einstellungen → Automationen & Szenen → Blueprints → Blueprint
importieren** mit der URL
`https://github.com/jensstark/ha-fortune/blob/main/blueprints/automation/fortune/fortune_notification.yaml`.

## Beispiele

Spruch des Tages als Benachrichtigung:

```yaml
automation:
  - alias: Spruch des Tages
    triggers:
      - trigger: time
        at: "07:30:00"
    actions:
      - action: fortune.get
        data:
          sources: "70% pratchett 30% startrek"
          length_filter: short
        response_variable: keks
      - action: notify.mobile_app_handy
        data:
          title: Glückskeks
          message: "{{ keks.text }}"
```

### Den ganzen Spruch anzeigen

Entitäts- und Kachelkarten zeigen den Sensorzustand: eine Zeile, höchstens
255 Zeichen. Vollständig und so formatiert, wie `fortune` ihn ausgibt
(Zeilenumbrüche, eingerückte „-- Autor“-Zeilen, ASCII-Art), zeigt ihn eine
Markdown-Karte mit dem Attribut `text` als Codeblock. Diese Dashboard-Ansicht
zeigt den Spruch, eine Taste für einen neuen und die Listenwahl:

````yaml
title: Fortune
path: fortune
cards:
  - type: markdown
    title: Fortune
    content: |
      ```text
      {{ state_attr('sensor.fortune_spruch', 'text') }}
      ```
  - type: button
    entity: button.fortune_neuer_gluckskeks
    show_state: false
    tap_action:
      action: perform-action
      perform_action: button.press
      target:
        entity_id: button.fortune_neuer_gluckskeks
    hold_action:
      action: none
  - type: tile
    entity: select.fortune_listen
    features:
      - type: select-options
````

Die Taste zieht mit einem Tipp einen neuen Spruch; sie zeigt keine „zuletzt
gedrückt“-Zeit und öffnet keinen Verlauf. Die Karten übernehmen ihre Namen von
den Entitäten und folgen damit der Sprache deines Home Assistant; nur der
Kartentitel `Fortune` ist fester Text.

Die Entitäts-IDs gegen die deines Profils tauschen (mit englischer Oberfläche
heißen sie `sensor.fortune_fortune`, `button.fortune_draw_new_fortune` und
`select.fortune_lists`). Wer lieber kurze Sprüche hat, die in jede Karte
passen, schaltet im Profil „Höchstens 255 Zeichen“ ein.

Alle Ferengi-Regeln über Profit:

```yaml
action: fortune.search
data:
  sources: rules-of-acquisition
  pattern: profit
  ignore_case: true
  max_results: 100
response_variable: treffer
```

## Einsatzideen

- Spruch des Tages per Push, auf einem E-Paper-Display oder dem Dashboard
- Begrüßung bei Ankunft oder Gute-Nacht-Spruch per Sprachausgabe
  (`length_filter: short`)
- `wait: true` in einem Skript, das danach den Bildschirm wechselt, wie früher
  beim Logout
- Zitatesuche (`fortune.search`) für Assist oder Skripte

## Datenaktualisierung

Fortune fragt nichts ab. Ein Profil zieht beim Start, im eingestellten
Intervall, zur täglichen Ziehzeit, auf Knopfdruck, bei `homeassistant.update_entity` und nach jeder
Profiländerung neu. Die Aktionen ziehen bei jedem Aufruf, unabhängig vom
Sensor. Ein Sensorzustand ist ein gespeicherter Wert: Lesen zieht keinen neuen
Spruch; wenn jeder Aufruf frisch sein soll, `fortune.get` verwenden. Die
Datenbanken werden beim Laden der Integration und nach `fortune.strfile` gelesen.

## Bekannte Einschränkungen

- Ein Sensorzustand fasst höchstens 255 Zeichen (Grenze von Home Assistant).
  Längere Sprüche enden im Zustand mit `…`, `truncated` ist dann `true`; der
  vollständige Text steht im Attribut `text`, das nicht im Verlauf gespeichert
  wird. Zum Anzeigen die Markdown-Karte oben statt einer Entitätskarte nehmen
  oder im Profil „Höchstens 255 Zeichen“ einschalten.
- Mitgeliefert werden nur englische Datenbanken; eigene in jeder Sprache sind
  möglich.
- Wo das echte fortune bei unerfüllbaren Längenwünschen endlos sucht (Manpage,
  `-n`), meldet die Integration einen Fehler.
- Längen werden wie in fortune.c in Bytes gezählt, inklusive des letzten
  Zeilenumbruchs.
- `-w` verzögert nur die Aktion selbst, nie Home Assistant.

## Fehlerbehebung

- **Reparaturhinweis „Fortune-Profil … funktioniert nicht“**: Eine Quelle des
  Profils existiert nicht mehr (etwa `.dat` gelöscht) oder die Längengrenze
  schließt alles aus. Profil neu konfigurieren; der Hinweis verschwindet beim
  nächsten erfolgreichen Zug.
- **Eigene Datei taucht nicht auf**: `fortune.strfile` aufrufen und prüfen, dass
  die Datei im eingestellten Ordner liegt. `fortune.list_files` zeigt, welche
  Dateien verwendet würden.
- **Integration startet nicht**: Diagnose herunterladen (Integration → ⋮ →
  Diagnose herunterladen). Sie enthält Ordner, Datenbanken und Profilzustände,
  aber keine Spruchtexte.

## Entfernen

1. **Einstellungen → Geräte & Dienste → Fortune → ⋮ → Löschen**.
2. Die Integration im Marketplace entfernen oder, bei Installation von Hand,
   `/config/custom_components/fortune` löschen und Home Assistant neu starten.
3. Optional den Ordner für eigene Datenbanken (`/config/fortune`) löschen.

## Lizenzen

Der Code steht unter der [MIT-Lizenz](LICENSE) (siehe auch [NOTICE](NOTICE)). Die Spruch-Datenbanken stammen
aus fortune-mod (BSD-Lizenz, siehe
`custom_components/fortune/databases/LICENSE-fortune-mod.txt`); die
Ferengi-Regeln erzeugt `tools/build_databases.py` aus fortune-mods CSV. Wie im
Original enthalten die anstößigen Datenbanken rassistische, sexistische und
andere beleidigende Witze.
