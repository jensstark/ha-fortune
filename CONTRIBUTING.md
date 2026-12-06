# Contributing

Bug reports and pull requests are welcome at
https://github.com/jensstark/ha-fortune.

## Development setup

Python 3.13 is used for the test environment.

```bash
python3.13 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements_test.txt
```

## Checks

Run everything the CI runs before you push:

```bash
ruff check .
ruff format --check .
mypy --strict custom_components/fortune
pytest --cov=custom_components.fortune --cov-report=term-missing
python tools/check_databases.py
```

Test coverage of the integration is 100 %; keep it above 95 %
(Home Assistant's `test-coverage` rule).

## Layout

| Path | Content |
|---|---|
| `custom_components/fortune/engine.py` | fortune(6) itself: strfile format, probabilities, search. No Home Assistant imports. |
| `custom_components/fortune/coordinator.py` | runtime data, one coordinator per profile, repair issues |
| `custom_components/fortune/config_flow.py` | setup, reconfiguration and the profile subentry flow |
| `custom_components/fortune/services.py` | the actions |
| `custom_components/fortune/sensor.py`, `button.py`, `select.py` | entities |
| `custom_components/fortune/databases/` | the bundled databases (generated, do not edit by hand) |
| `custom_components/fortune/quality_scale.yaml` | status of every Integration Quality Scale rule |
| `tools/` | database build, checks and release helpers |

## Translations

The user interface follows the Home Assistant language in English
(`strings.json`, `translations/en.json`), French (`fr.json`), Italian
(`it.json`), German (`de.json`) and Spanish (`es.json`) – EFIGS.

- `strings.json` and `translations/en.json` must stay identical.
- Every key needs every language; add new keys to all six files.
  `test_translations_complete` checks keys and `{placeholders}`.
- French uses the formal *vous*, German, Italian and Spanish the informal
  form, as Home Assistant itself does.
- Exceptions use translation keys (`exception-translations` rule); the keys of
  `FortuneError` in `engine.py` are listed under `exceptions` and, where the
  profile flow can show them, under `config_subentries.profile.error`.

## Rebuilding the databases

The databases come from [fortune-mod](https://github.com/shlomif/fortune-mod):

```bash
git clone --depth 1 https://github.com/shlomif/fortune-mod.git /tmp/fortune-mod
python tools/build_databases.py /tmp/fortune-mod/fortune-mod custom_components/fortune/databases
python tools/check_databases.py
```

The script installs the same files as fortune-mod's CMake build: the
inoffensive cookies, `rules-of-acquisition` generated from its CSV, and the
offensive cookies ROT13-encoded in `off/`.

**Line endings matter.** The `.dat` files store byte offsets into the text
files. `.gitattributes` keeps every file LF-only; on Windows do not disable
it, and run `tools/check_databases.py` if in doubt.

## Releases

See [PUBLISHING.md](PUBLISHING.md).
