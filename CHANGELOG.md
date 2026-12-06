# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[semantic versioning](https://semver.org/).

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
