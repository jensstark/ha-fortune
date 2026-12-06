# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[semantic versioning](https://semver.org/).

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
