# Publishing guide

From this folder to a public GitHub repository, a release and an entry in the
Home Assistant Marketplace catalog. Steps 1 to 7 take about half an hour; the
catalog review (step 9) takes months.

This copy is prepared for the GitHub account `jensstark` and the repository
name `ha-fortune`.

## 0. Prerequisites

- A GitHub account. The catalog pull request must come from a **personal**
  account, not an organization.
- [Git](https://git-scm.com/downloads). On Windows the installer's defaults are
  fine; `.gitattributes` in this repository keeps the line endings right.
- Optional: the [GitHub CLI](https://cli.github.com/) (`gh`), which shortens
  steps 2, 4 and 7.

## 1. GitHub name and repository name

Already done for `jensstark/ha-fortune`: `codeowners`, `documentation` and
`issue_tracker` in `custom_components/fortune/manifest.json` (all three are
required by hassfest and the catalog) and the links in the READMEs and guides.

If you choose another repository name, replace `jensstark/ha-fortune` in
`manifest.json`, `README.md`, `README.de.md`, `CONTRIBUTING.md` and this guide.
(`tools/set_owner.py` does this for a fresh copy that still contains the
placeholder `YOUR_GITHUB_USER`.)

## 2. Create the repository on GitHub

On https://github.com/new:

| Field | Value |
|---|---|
| Repository name | `ha-fortune` |
| Description | `fortune(6) for Home Assistant, with the fortune-mod databases` |
| Visibility | **Public** (the Marketplace only reads public repositories) |
| Initialize | leave *everything* unticked: no README, no .gitignore, no license |

Or with the GitHub CLI:

```bash
gh repo create ha-fortune --public \
  --description "fortune(6) for Home Assistant, with the fortune-mod databases"
```

## 3. Push the code

Tell git who you are (once per computer; use the address of your GitHub
account so the commits are linked to it):

```bash
git config --global user.name "Jens Stark"
git config --global user.email "jens@stark.net"
```

```bash
git init -b main
git add .
git commit -m "Fortune 1.1.0"
git remote add origin https://github.com/jensstark/ha-fortune.git
git push -u origin main
```

Then check the line endings once (important on Windows):

```bash
python tools/check_databases.py      # must end with "0 problems"
```

## 4. Repository settings

On the repository page:

1. **About** (cog wheel on the right): description as above, and these
   **topics**: `home-assistant`, `homeassistant`, `hacs`,
   `home-assistant-integration`, `home-assistant-custom-component`, `fortune`,
   `fortune-cookie`.
2. **Settings → General → Features**: **Issues** on.
3. **Settings → Actions → General**: *Allow all actions*; *Workflow
   permissions*: *Read repository contents* is enough (the release workflow
   asks for write access itself).

With the GitHub CLI:

```bash
gh repo edit --enable-issues \
  --add-topic home-assistant,homeassistant,hacs,home-assistant-integration,home-assistant-custom-component,fortune,fortune-cookie
```

## 5. Wait for green checks

Under **Actions** three workflows run after every push:

| Workflow | Checks | Needed for the catalog |
|---|---|---|
| Validate → HACS | repository structure, `hacs.json`, description, topics, issues, brand images, releases | yes, without any `ignore` |
| Validate → hassfest | `manifest.json`, translations, `services.yaml`, icons, config flow | yes |
| Tests | ruff, mypy `--strict`, pytest with coverage, database check | no, but keeps you honest |

Before the first release the HACS check reports a missing release; that is
expected and fixed in step 6. Any other red check: open it, read the message,
fix, push again.

## 6. The first release

The catalog needs at least one full GitHub release; a tag alone is not enough.

1. Make sure the version in `custom_components/fortune/manifest.json` and the
   newest section in `CHANGELOG.md` agree (currently `1.1.0`).
2. Tag and push:
   ```bash
   git tag v1.1.0
   git push origin v1.1.0
   ```
3. The **Release** workflow runs the tests, checks that tag and manifest
   version match, and creates the GitHub release with the CHANGELOG section as
   notes. Without the workflow: **Releases → Draft a new release**, choose the
   tag, paste the CHANGELOG section, **Publish release**.
4. Run **Actions → Validate → Run workflow** once more; now everything must be
   green.

## 7. Install from your repository yourself

This proves that the Marketplace can install the repository.

1. In Home Assistant first delete the manually copied
   `/config/custom_components/fortune` folder (keep the Fortune entry and its
   settings; they survive), because the Marketplace refuses a second source for
   the same domain.
2. **Settings → Marketplace → ⋮ → Add from link**:
   `https://github.com/jensstark/ha-fortune`, type **Integration**.
   Custom repositories need the GitHub connection in the Marketplace.
3. Install *Fortune*, restart Home Assistant, check that the profiles work.

From now on users can install Fortune the same way, without the catalog.

## 8. Before you submit: a checklist

- [ ] Repository public, with description, topics, README and issues enabled
- [ ] `manifest.json` has `domain`, `documentation`, `issue_tracker`,
      `codeowners`, `name`, `version` (no placeholder `YOUR_GITHUB_USER` left)
- [ ] `hacs.json` with `name`
- [ ] `custom_components/fortune/brand/icon.png` present
- [ ] at least one published release
- [ ] HACS validation green **without** `ignore`
- [ ] hassfest green
- [ ] repository not archived

## 9. Submit to the Marketplace catalog

The Marketplace catalog is the `hacs/default` repository on GitHub.

1. Fork https://github.com/hacs/default (with your personal account).
2. In the fork, on a new branch from `master`, edit the file `integration`
   (a JSON list) and add
   ```json
   "jensstark/ha-fortune",
   ```
   in **alphabetical order**, not at the end. Case matters.
3. Open the pull request against `hacs/default` from your personal account and
   fill in the template completely:
   - link to the latest release, e.g.
     `https://github.com/jensstark/ha-fortune/releases/tag/v1.1.0`
   - link to a green HACS validation run (Actions → Validate → the run → copy
     the URL)
   - link to a green hassfest run (same run, hassfest job)
4. Do not request reviews from anyone. Incomplete PRs are closed without
   comment; small problems move the PR to draft.
5. Wait. New additions take months. Keep the checks green in the meantime
   (they also run nightly); after the merge Fortune appears in the Marketplace
   with the next catalog update.

**A possible snag.** The offensive databases (racist, sexist and other
insulting jokes from fortune-mod) are bundled, though only used with `-a` or
`-o` and stored ROT13-encoded. None of the published catalog rules covers this,
but a reviewer may still ask about it. If that happens, a variant without the
`off/` folder (users can add offensive databases themselves via
`fortune.strfile`) is the obvious fallback.

## 10. Later releases

1. Change the code, keep the checks green.
2. Raise `version` in `manifest.json` (semantic versioning: `1.1.1` for fixes,
   `1.2.0` for features, `2.0.0` for breaking changes).
3. Add a section to the top of `CHANGELOG.md`.
4. Commit, then `git tag vX.Y.Z` and `git push origin main vX.Y.Z`.

The Marketplace offers the new release as an update; for custom repositories
it checks every 48 hours.
