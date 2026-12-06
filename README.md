# Fortune for Home Assistant

[![Validate](https://github.com/jensstark/ha-fortune/actions/workflows/validate.yml/badge.svg)](https://github.com/jensstark/ha-fortune/actions/workflows/validate.yml)
[![Tests](https://github.com/jensstark/ha-fortune/actions/workflows/tests.yml/badge.svg)](https://github.com/jensstark/ha-fortune/actions/workflows/tests.yml)

*English · [Deutsch](README.de.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md)*

The classic Unix program **fortune(6)** as a Home Assistant integration, bundled
with the complete English databases of
[fortune-mod](https://github.com/shlomif/fortune-mod).

- 45 databases with 16,299 fortunes (art, computers, startrek, pratchett,
  rules-of-acquisition, zippy …)
- 26 offensive databases with 6,392 fortunes in `off/`, stored ROT13-encoded as
  in the original and only used with `-a` or `-o`
- every option of the man page: `-a -c -e -f -i -l -m -n -s -w` and
  `[n%] file/dir/all`, plus `-o` from fortune-mod
- your own databases in the classic strfile format
- user interface in English, French, Italian, German and Spanish, following
  the language of your Home Assistant

## What the integration creates

| Device | Entity | Content |
|---|---|---|
| each **profile** | `sensor.<profile>_fortune` | the current fortune (state: one line, at most 255 characters, cut at a word with `…`) |
| | attributes | `text` (complete), `truncated` (state was shortened), `file`, `length`, `offensive`, `wait_seconds`, `formatted` (with the file name when `-c` is on) |
| | `button.<profile>_draw_new_fortune` | draws a new fortune now |
| | `select.<profile>_lists` | *Standard*, *All lists (-a)* or *Offensive only (-o)* for the profile (configuration) |
| | `sensor.<profile>_cookie_file` | file of the current fortune (disabled by default) |
| **Fortune databases** | `sensor.fortune_databases_databases` | number of databases (diagnostic) |
| | `sensor.fortune_databases_fortunes` | number of fortunes (diagnostic) |
| | `sensor.fortune_databases_offensive_fortunes` | number of offensive fortunes (diagnostic, disabled by default) |

Entity IDs follow the language of your Home Assistant; in German the fortune
sensor is `sensor.<profile>_spruch`, for example.

A **profile** is a saved fortune command line such as "Star Trek, short
fortunes only, every hour". Add as many as you like; each becomes a device.

## Installation

Requires Home Assistant 2026.3 or newer.

### Marketplace (recommended)

One click:

[![Open Fortune in the Marketplace of your Home Assistant](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=jensstark&repository=ha-fortune&category=integration)

The button opens Fortune in the Marketplace of your own Home Assistant (via
my.home-assistant.io; your address stays in your browser). Choose
**Download**, then restart Home Assistant. Without the button:

1. **Settings → Marketplace → ⋮ → Add from link**, enter
   `https://github.com/jensstark/ha-fortune`, type *Integration*.
   (Once the repository is in the default catalog, just search for *Fortune*.)
2. Install *Fortune* and restart Home Assistant.

### Manual

1. Copy `custom_components/fortune` to `/config/custom_components/fortune`
   (File editor, Samba, SSH …).
2. Restart Home Assistant.

### Set up

[![Set up Fortune in your Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=fortune)

1. Or: **Settings → Devices & services → Add integration → Fortune**.
2. Confirm the folder for your own databases. Fortune creates a first profile,
   "Fortune", that draws from all inoffensive databases every hour.

| Parameter | Meaning |
|---|---|
| Folder for your own databases | relative to `/config` or absolute, default `fortune`. Created if missing, together with `off/` inside it. Can be changed later with **Reconfigure**. |

## Profiles

**Fortune → Add fortune profile**; change one with the cog wheel next to it.

| Field | fortune | Meaning |
|---|---|---|
| Name | | name of the profile and its device |
| Databases | `file …` | multi-select of the inoffensive databases with their number of fortunes, your own included; weighted by size (equally with `-e`) |
| Offensive databases | `off/file …` | multi-select of the offensive databases in `off/`; combined with the list above and used whatever *Lists* says |
| Quick selection | | *Select all inoffensive*, *Select all offensive*, *Select all* or *Select none*; after confirming, the form comes back with the lists filled, ready to adjust |
| Set percentages | `[n%] file …` | opens a second page with a percentage field for every selected database; empty fields share the rest. The page also has *Further sources* for directories or `all`, as on the command line. Without percentages, all selected databases are weighted by size; if both lists are empty, all standard databases are used. |
| Lists | `-a` / `-o` | dropdown: *Standard* (inoffensive only), *All lists* (`-a`: inoffensive and offensive; a plain name such as `art` uses `art` and `off/art` together) or *Offensive only* (`-o`: only `off/`) |
| Equal file sizes | `-e` | every file equally likely instead of weighted by its number of fortunes |
| Length | `-s` / `-l` | short only, long only or any |
| Short/long limit | `-n` | default 160 characters |
| At most 255 characters | `-s -n 255` | only fortunes that fit completely into the sensor state, so nothing is cut; a smaller limit above still applies; not with *long only* |
| No repeats | | the last N fortunes (default 20) are not drawn again; 0 = off. Kept in memory, so a restart forgets them; with very few matching fortunes a repeat is still possible |
| Show cookie file | `-c` | `formatted` starts with `(file)` and `%` |
| Draw interval | | minutes; 0 = only via the button, `homeassistant.update_entity` or an action |
| Daily draw time | | optional: also draw every day at this time, e.g. a fortune of the day at 07:00; with interval 0 only then |

The list choice is also a dropdown on the profile device. Changing it saves the
profile and draws a new fortune right away. Only one of `-a` and `-o` can be
active; profiles from version 1.1 with both set behave as `-a`, as
fortune-mod does.

Percentages follow the man page: sources without a percentage share the
remainder by size (equally with `-e`). A total above 100 %, a total below 100 %
with no source to take the rest, or 100 % plus sources without a percentage is
rejected.

### Profile card

Easier than the dialog: put the **Fortune profile** card on a dashboard (edit
dashboard → add card → *Fortune profile*, or in YAML):

```yaml
type: custom:fortune-profile-card
profile: Star Trek   # optional: stay on this profile (name or id)
```

At the top it manages the profiles: switch between them with the chips, *+ New profile*, rename in the *Name* field, *Copy*, and *Delete profile* (click twice). Below that it lists every database as a tick box, in two groups (inoffensive and
offensive) with *All* and *None* buttons and its number of fortunes, and a
percentage field next to each. Below are lists, length, no repeats, interval,
daily draw time, free sources and the switches. Every change is checked by
drawing once and saved at once (*Saved* in the corner); an invalid setting is
shown in red and not saved. The card ships with the integration and loads by
itself; after an update reload the browser once. Only administrators can use
it. The settings dialog still works too; both change the same profile.

## Actions

All actions return their result as a response (`response_variable`).
`config_entry_id` may be omitted; there is only one Fortune configuration.

| Action | equivalent | Response |
|---|---|---|
| `fortune.get` | `fortune [-a] [-o] [-c] [-e] [-s\|-l] [-n] [-w] [sources]` | `text`, `file`, `length`, `offensive`, `wait_seconds`, `formatted`. With `wait: true` the action waits `wait_seconds` (length/20, at least 6 s) before it returns. |
| `fortune.search` | `fortune -m pattern [-i]` | `total`, `returned`, `truncated`, `matches` (file and text), `database` (a valid fortune file; with `show_file` each match is preceded by its file name in parentheses, as when standard error is redirected) |
| `fortune.list_files` | `fortune -f` | `files` (name, percent, fortunes, depth, type) and `text` |
| `fortune.strfile` | `strfile [-x] file` | creates the `.dat` index of one of your own databases |

`fortune.search` takes basic regular expressions as in `grep`: `\(…\)`,
`\{n,m\}`, `\|`, `\<word\>`, `[[:digit:]]`. It searches the fortunes the other
options select, so `-s`, `-l`, `-a` and `-o` apply.

## Your own databases

A database is a plain text file plus a `.dat` index next to it, exactly as in
`/usr/share/games/fortunes` on Linux. Your own databases live in the folder
chosen at setup (default `fortune`, i.e. `/config/fortune/`); offensive ones go
into its subfolder `off/` (`/config/fortune/off/`). Both folders are created by
the integration.

### 1. Write or get the text file

- Plain text in **UTF-8**, one fortune after the other, separated by lines that
  contain only `%`. The file name, without an extension, is the database name:

  ```
  The best way to predict the future is to invent it.
  		-- Alan Kay
  %
  Hello!
  ```

- Line breaks and indentation are kept exactly as written. Windows line endings
  (CRLF) are fine.
- Existing databases work too: copy them from a Linux machine
  (`/usr/share/games/fortunes/`, for example from the Debian packages
  `fortunes-de`, `fortunes-fr` …) or from the fortune-mod sources.

### 2. Copy it into Home Assistant

Any way that reaches the configuration folder works:

| Way | Target |
|---|---|
| Samba share app | `\\homeassistant\config\fortune\` (Windows) or `smb://homeassistant/config/fortune/` |
| File editor or Studio Code Server app | `/config/fortune/` (upload the file) |
| SSH / Terminal app | `/config/fortune/` (`scp my-quotes root@homeassistant:/config/fortune/`) |

Offensive databases go into `off/` instead.

### 3. Create the index

Run the action `fortune.strfile` once per file, for example in
**Developer tools → Actions** in YAML mode:

```yaml
action: fortune.strfile
data:
  file: my-quotes
```

For a file in `off/` use `file: off/my-quotes`; add `rotated: true` if the
text is ROT13-encoded, as the offensive fortune-mod databases are. The action
answers with the number of fortunes and the longest and shortest length, and
loads the database at once.

If you copied a database **together with its `.dat` file** from Linux and the
text is unchanged, you can skip this step: reload the integration instead
(**Settings → Devices & services → Fortune → ⋮ → Reload**), because databases
are read when the integration loads.

### 4. Use it

The database is available as source `my-quotes`, appears in the database list
of the profiles and is part of "all databases". Your own files take precedence
over bundled ones of the same name. `fortune.list_files` lists every database
with its number of fortunes, to check that yours is there.

As the man page says: **delete the `.dat` file and the database is ignored**,
while the text stays. **Call `fortune.strfile` again after every change to a
text file**; an outdated index cuts fortunes in the wrong places.

## Blueprint: fortune as a notification

[![Import the blueprint into your Home Assistant](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fjensstark%2Fha-fortune%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffortune%2Ffortune_notification.yaml)

The blueprint sends a fortune as a notification – every morning at 07:00 by
default, or on any trigger you pick, for example a person arriving home. In
the notification action, `{{ fortune }}` is the text and `{{ fortune_file }}`
its database. Inputs: when, notification action, lists, sources and *Short
fortunes only* (on by default, so fortunes fit on a phone or watch).

Without the button: **Settings → Automations & scenes → Blueprints → Import
blueprint** with the URL
`https://github.com/jensstark/ha-fortune/blob/main/blueprints/automation/fortune/fortune_notification.yaml`.

## Examples

Fortune of the day as a notification:

```yaml
automation:
  - alias: Fortune of the day
    triggers:
      - trigger: time
        at: "07:30:00"
    actions:
      - action: fortune.get
        data:
          sources: "70% pratchett 30% startrek"
          length_filter: short
        response_variable: cookie
      - action: notify.mobile_app_phone
        data:
          title: Fortune cookie
          message: "{{ cookie.text }}"
```

### Showing the whole fortune

Entity and tile cards show the sensor state: one line, at most 255 characters.
To see a fortune complete and formatted as `fortune` prints it (line breaks,
indented `-- Author` lines, ASCII art), put the `text` attribute into a
Markdown card as a code block. This dashboard view shows the fortune, a
button for a new one and the list choice:

````yaml
title: Fortune
path: fortune
cards:
  - type: markdown
    title: Fortune
    content: |
      ```text
      {{ state_attr('sensor.fortune_fortune', 'text') }}
      ```
  - type: button
    entity: button.fortune_draw_new_fortune
    show_state: false
    tap_action:
      action: perform-action
      perform_action: button.press
      target:
        entity_id: button.fortune_draw_new_fortune
    hold_action:
      action: none
  - type: tile
    entity: select.fortune_lists
    features:
      - type: select-options
````

The button draws a new fortune with one tap; it shows no "last pressed" time
and opens no history. The cards take their names from the entities, so they
follow the language of your Home Assistant; only the card title `Fortune` is
fixed text.

Replace the entity IDs with those of your profile (with a German interface
they are `sensor.fortune_spruch`, `button.fortune_neuer_gluckskeks` and
`select.fortune_listen`). If you prefer short fortunes that fit any card,
turn on *At most 255 characters* in the profile.

Every Ferengi rule about profit:

```yaml
action: fortune.search
data:
  sources: rules-of-acquisition
  pattern: profit
  ignore_case: true
  max_results: 100
response_variable: hits
```

## Use cases

- a fortune of the day as a push message, on an e-paper display or a dashboard
- a greeting on arrival or a good-night fortune via text-to-speech
  (`length_filter: short`)
- `wait: true` in a script that switches screens afterwards, like the classic
  logout fortune
- quote search (`fortune.search`) for Assist or scripts

## How data is updated

Fortune polls nothing. A profile draws a new fortune at startup, at its
interval, at its daily draw time, when its button is pressed, on `homeassistant.update_entity` and
after every change to the profile. The actions draw on every call,
independently of the sensor. A sensor state is a stored value: reading it never
draws a new fortune; use `fortune.get` when every call needs a fresh one.
Databases are read when the integration loads and after `fortune.strfile`.

## Known limitations

- A sensor state can hold at most 255 characters (a Home Assistant limit).
  Longer fortunes end with `…` in the state and `truncated` is `true`; the
  complete text is in the `text` attribute, which is not recorded in the
  history. Show it with the Markdown card above instead of an entity card,
  or turn on *At most 255 characters* in the profile.
- Only English databases are bundled; your own can be in any language.
- Where the real fortune loops forever on impossible length requests (man
  page, `-n`), the integration reports an error.
- Lengths are counted in bytes including the final newline, as fortune.c does.
- `-w` only delays the action itself, never Home Assistant.

## Troubleshooting

- **Repair issue "Fortune profile … does not work"**: a source of the profile
  no longer exists (for example its `.dat` was deleted) or the length limit
  excludes everything. Reconfigure the profile; the issue disappears with the
  next successful draw.
- **Own file does not show up**: call `fortune.strfile` and check that the file
  is in the configured folder. `fortune.list_files` shows which files would be
  used.
- **Integration does not start**: download the diagnostics (integration → ⋮ →
  Download diagnostics). They contain folders, databases and profile states,
  but no fortune texts.

## Removal

1. **Settings → Devices & services → Fortune → ⋮ → Delete**.
2. Remove the integration in the Marketplace, or delete
   `/config/custom_components/fortune` if you installed it manually, and
   restart Home Assistant.
3. Optionally delete the folder for your own databases (`/config/fortune`).

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md) for tests and checks and
[PUBLISHING.md](PUBLISHING.md) for releases and the Marketplace catalog.

## Licenses

The integration code is under the [MIT License](LICENSE) (see also [NOTICE](NOTICE)). The fortune databases
come from fortune-mod (BSD license, see
`custom_components/fortune/databases/LICENSE-fortune-mod.txt`); the Ferengi
rules are generated from fortune-mod's CSV by `tools/build_databases.py`. As in
the original, the offensive databases contain racist, sexist and otherwise
insulting jokes.
