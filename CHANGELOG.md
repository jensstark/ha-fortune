# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[semantic versioning](https://semver.org/).

## 1.5.6 - 2026-12-14

### Security
- The `sources` of `fortune.get`, `fortune.search` and `fortune.list_files`
  (and of profiles) only reach databases inside the library folders: absolute
  paths and `..` segments are rejected, and symbolic links that lead out of
  the library folders are not followed. Before, any logged-in user could read
  or list text files elsewhere that had a `.dat` file next to them.

## 1.5.5 - 2026-12-06

### Fixed
- After an update the browser loads the new profile card instead of a cached
  one: the card's address now changes with its content, not only with the
  version.

## 1.5.4 - 2026-12-06

### Added
- Profile card for dashboards (`custom:fortune-profile-card`), shipped with the
  integration and loaded automatically, built from Home Assistant's own
  elements:
  - profiles: switch between them, add a new one, copy, rename and delete
    (with a confirmation click); with `profile:` in the card configuration the
    card stays on that one profile;
  - databases as chips in two groups (inoffensive / offensive), each with
    *All* and *None*;
  - *Shares*: a percentage field for every selected database;
  - *Settings*: lists, length, no repeats, interval, daily draw time, the
    switches and free sources.

  Every change is checked by drawing once and saved at once. Administrators
  only. The settings dialog stays as it is; both change the same profile.

## 1.5.3 - 2026-12-06

### Changed
- Profile settings without typing: a *Quick selection* (select all inoffensive,
  all offensive, all, none) fills the two database lists, and *Set
  percentages* opens a second page with a percentage field per selected
  database. The free sources field moved there as *Further sources* for
  directories and `all`. Existing profiles are converted when they are opened.

## 1.5.2 - 2026-12-06

### Changed
- The profile settings list the databases in two selections: the inoffensive
  ones and the offensive ones from `off/`, each with its number of fortunes.
  Existing profiles keep their selection.

## 1.5.1 - 2026-12-06

### Changed
- *At most 255 characters* is a profile setting only again; the switch on the
  profile device from 1.5.0 is removed automatically.
- German: the draw button is called "Neuer Glückskeks".

## 1.5.0 - 2026-12-06

### Added
- Profile option *No repeats*: the last N fortunes (default 20) are not drawn
  again.
- Profile option *Daily draw time*: also draw a new fortune every day at a
  fixed time, e.g. a fortune of the day at 07:00.
- Switch *At most 255 characters* on every profile device.
- Blueprint *Fortune – send a fortune as a notification* with a one-click
  import button in the README.
- README in French, Italian and Spanish.

## 1.4.0 - 2026-12-06

### Added
- French, Italian and Spanish user interface (EFIGS together with English and
  German): setup, profiles, entity names, dropdown options, repairs, errors and
  all actions follow the language of Home Assistant.
- A test checks that every language has all keys and placeholders.

### Changed
- Documentation: the example dashboard uses a plain button for a new fortune
  (one tap, no "last pressed" time or history) and the list choice as a
  dropdown on its tile. Card names come from the entities, so they follow the
  language of Home Assistant.

## 1.3.0 - 2026-12-06

### Added
- Profile option *At most 255 characters*: only fortunes that fit completely
  into the sensor state are drawn (like `-s -n 255`), so nothing is cut.
- Documentation: a ready-made dashboard view with a Markdown card that shows
  the complete fortune as a code block, formatted as `fortune` prints it,
  plus the draw button and the list choice.
- Step-by-step guide for installing databases by hand (file format, copying
  via Samba, File editor or SSH, creating the index, offensive and ROT13
  files, databases copied from Linux with their `.dat`).
- One-click buttons in the README: open Fortune in the Marketplace and start
  its setup (My Home Assistant links).

## 1.2.0 - 2026-12-06

### Changed
- The switches *Offensive only (-o)* and *All lists (-a)* are replaced by one
  dropdown *Lists* (Standard / All lists / Offensive only), on the profile
  device and in the profile settings, so only one of `-a` and `-o` can be
  chosen. The old switches are removed automatically.
- Fortunes longer than 255 characters are shortened in the sensor state at a
  word boundary with `…` and put on one line; the new attribute `truncated`
  says so. The complete text stays in the `text` attribute.

## 1.1.0 - 2026-12-06

### Added
- Switches *Offensive only (-o)* and *All lists (-a)* on every profile device.
- Multi-select of all available databases (bundled, offensive and your own) in
  the profile settings; combined with the free-text sources.
- English and German documentation, GitHub workflows (HACS, hassfest, tests,
  release) and a publishing guide.

### Changed
- The platform list moved to `const.py`.

## 1.0.0 - 2026-12-06

### Added
- First release: fortune(6) with all options of the man page plus `-o`,
  the English fortune-mod databases including the offensive ones, profiles as
  config subentries with sensor and button, the actions `fortune.get`,
  `fortune.search`, `fortune.list_files` and `fortune.strfile`, diagnostics,
  repair issues and an English/German user interface.
