# Contributing

Use a topic branch and open a pull request against `main`. Describe the change, versions tested, upgrade impact and any new permissions or network traffic. Use only synthetic examples and screenshots. For sensitive reports see [SECURITY.md](SECURITY.md).

## Local checks

On Linux use Python 3.10 or later, OpenSSL and PyYAML. Agent installations do not require PyYAML. From the repository root:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install 'PyYAML>=6,<7'
.venv/bin/python -B -m unittest discover -s tests -v
.venv/bin/python -B tools/build.py
```

In `dist/`, run `sha256sum -c SHA256SUMS`. Never commit `dist/`, generated installers, secrets or host profiles. The offline tests need no lab credentials. The optional synthetic benchmark is described in `BENCHMARK.md`.

## Project layout

- `src/kscl/` contains the installer, local read-only collector, cache, scheduling and certificate sync. `src/grafana/` installs the optional PostgreSQL integration.
- `zabbix/7.0/` holds both YAML variants. Preserve stable UUIDs, keys and macro references. Edit the Russian export and translations in `tools/english.py` and `tools/item_names.json` together with the English export. Tests compare both languages. Update `METRICS.md` for key changes.
- `grafana/postgresql/` contains source dashboard JSON and SQL. Test both languages and partial coverage. Do not embed real datasource IDs. Dashboard UIDs must stay stable.
- `tools/build.py` reads `VERSION` and assembles the release and the Community tree from the same inputs. Update both quick starts and `CHANGELOG.md` when changing versions.

## Release checklist

1. Run tests and build from a clean checkout. Check the archive manifest, nested zipapps, checksums, links and images. Review `git diff --cached` and commit email before publishing.
2. Import the English export into an empty Zabbix 7.0 instance. Link a synthetic host and check items, triggers, LLD and dashboard references. Test the alternative localization separately; it shares UUIDs.
3. On disposable KSC systems verify first installation, repeat installation, active PSK registration, all 12 sections, certificate sync and recovery. Verify PostgreSQL permissions, Grafana installation, repeated setup and the server filter on a test database.
4. Start the matching `## <version>` section of `CHANGELOG.md` with the release ZIP filename. Push the tested commit and its annotated `v<version>` tag. On a tag push, Actions verifies the version, runs both test jobs and creates a GitHub release with **only** the verified ZIP and `SHA256SUMS`. Check the release job and assets. If Actions is unavailable, upload those two files manually to the existing tag. Never move a published tag. GitHub's automatic source archives do not contain the installers.
5. For [Zabbix Community Templates](https://github.com/zabbix/community-templates), review the [guidelines](https://www.zabbix.com/documentation/guidelines/en/thosts/community_templates). Copy only `dist/community/Applications/Anti-Virus/template_kscl_hybrid/` to the matching category in a fork. Include the uncompressed English YAML, README and `files/` exactly once. Do not submit the distribution ZIP, Russian exports, Grafana or generated `.pyz` files. Link the integration PR to the upstream release.
