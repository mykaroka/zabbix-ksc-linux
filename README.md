# Kaspersky Security Center Linux monitoring for Zabbix

[Русская инструкция](README.ru.md) · [Releases](https://github.com/mykaroka/zabbix-ksc-linux/releases) · [Grafana](grafana/README.md) · [Metrics](METRICS.md) · [Security](SECURITY.md)

Zabbix Agent 2 queries the local KSC Open API and reports service state, inventory, protection, tasks, licenses and collector health. Zabbix Server or Proxy independently checks reachability. No external scripts on Zabbix Server or endpoint polling are required.

## Quick start

1. **Download** `zabbix-ksc-linux-2.1.1.zip` and `SHA256SUMS` from [GitHub Releases](https://github.com/mykaroka/zabbix-ksc-linux/releases), not the automatic source ZIP. Run `sha256sum -c SHA256SUMS`, then `unzip zabbix-ksc-linux-2.1.1.zip -d kscl-2.1.1` and `cd kscl-2.1.1`.
2. **Zabbix 7.0, once.** Sign in to **Data collection → Templates → Import**. Upload `zabbix/template_kscl_hybrid.yaml` or its `.ru.yaml` counterpart, not both. Create the host group `KSCL`.
3. **Autoregistration.** Under **Administration → General → Autoregistration**, configure PSK only, identity `kscl-enrollment`, and a shared key generated once with `openssl rand -hex 32`. Under **Alerts → Actions → Autoregistration actions**, match metadata containing `KSCL-LINUX` and add three operations: add host, add to `KSCL`, link `KSCL Linux by Agent 2 hybrid`. This setting is global: coordinate with other administrators before changing it.
4. **Each KSC server.** Copy only `kscl/install-kscl.pyz`. Connect by SSH, [check the certificate](#open-api-certificate), then run `sudo python3 -I install-kscl.pyz --server zabbix.example.org --host kscl01.example.org` in the installer directory. Replace the names with your own. Supply the same PSK and the local `zabbix-monitor` password. If this account does not exist, append `--create-user ADMIN` to provision it. Check Latest data for `agent.ping=1`, `kscl.get.readiness=1` and `kscl.get.pending=0` after startup.
5. **Optional Grafana 11.** For local Grafana (systemd, SQLite, organization 1) and Zabbix PostgreSQL on the same machine, transfer only `grafana/install-grafana.pyz`. Run `sudo python3 -I install-grafana.pyz --language en --check`, then repeat without `--check`. Missing dashboards require one Grafana restart. No API token is needed. Verify **Dashboards → KSCL · Infrastructure overview**. Saved UI edits persist. For no restart or no file provisioning, use [SQL-only setup and manual import](grafana/README.md).

## What you get

**245 items · 41 triggers · 5 discovery rules · 10 Zabbix dashboard pages · 2 optional Grafana dashboards.** All 12 sections were tested on Astra Linux with KSC Linux 15.1.0.12199 and 16.0.0.254, Web Console 16.0.378 and Zabbix Server / Agent 2 7.0.10.

The screenshots use synthetic data for `KSCL01` and `KSCL02` and private IPv4 addresses from the [RFC 1918](https://www.rfc-editor.org/rfc/rfc1918) range `10.0.0.0/8`. A failed server keeps its own status while available servers still contribute to fleet totals.

![Grafana overview of KSCL01 and KSCL02, fleet health and active incidents](screenshots/en/grafana-overview.png)

<details>
<summary>Zabbix availability, collector diagnostics and network events</summary>

![Zabbix hybrid host dashboard for KSCL01](screenshots/en/zabbix-overview.png)

![Collector diagnostics and operating system distribution](screenshots/en/grafana-collector.png)

![Network events and synchronization trends](screenshots/en/grafana-events.png)

</details>

## Open API certificate

On the Administration Server, check `/var/opt/kaspersky/klnagent_srv/1093/cert/klserver.cer`. This is the public server chain, not the Web Console browser certificate. Kaspersky certificate references: [15.1](https://support.kaspersky.com/ksc-linux/15.1/206479), [16](https://support.kaspersky.com/ksc-linux/16/206479).

```sh
src=/var/opt/kaspersky/klnagent_srv/1093/cert/klserver.cer
sudo openssl x509 -in "$src" -noout -subject -issuer -dates -fingerprint -sha256
```

Verify the SHA-256 fingerprint independently. The installer and the five-minute timer use this Kaspersky path directly. Do not grant `zabbix` membership in `kladmins` or change Kaspersky permissions. Only this root-owned vendor path from `klnagent_srv` down permits group writes by trusted `kladmins`. The local TLS listener must present the exact leaf certificate. Custom `--certificate` paths require stricter permissions and do not enable automatic synchronization.

## Requirements and operation

The system agent includes `/etc/zabbix/kscl-monitor/agent.conf` for all KSCL UserParameters. Use distinct keys. `HostMetadata` is a single value, not a list of independent directives: use one line such as `HostMetadata=LINUX,ASTRA,KSCL-LINUX`. If using `HostMetadataItem`, verify the returned string contains `KSCL-LINUX`.

Both YAML files have the same UUIDs. Use one language per installation. The files are in `zabbix/7.0/` in a source checkout and `zabbix/` in the release ZIP. Grafana's language is independent. The Grafana installer embeds both SQL and JSON translations; it does not install Grafana or PostgreSQL.

Run `kscl/install-kscl.pyz` on each KSCL server with Python 3.9+, SQLite, systemd, OpenSSL and a trusted Zabbix Agent 2 7.x package repository. This installer configures and restarts the system Agent 2, not Kaspersky. Active monitoring uses TLS PSK and TCP 10051. Use unique technical FQDNs resolvable from the Zabbix server/proxy. Supply the internal `zabbix-monitor` password (server-scope `FUNC_AREA_COMMON` and `FUNC_AREA_GLOPER_SRV` read only). For a new account only, append `--create-user ADMIN` to provision it interactively.

```sh
sudo python3 -I install-kscl.pyz --server zabbix.example.org --host kscl.example.org
```

Enter the same shared PSK at the hidden prompt on each server, or supply `--psk-file /root/kscl.psk` (root-owned, 0600). The active agent registers directly. No controller or API token is needed. Never put the key in metadata. To rotate it, generate a new value once, update global autoregistration and the Encryption tab of all existing hosts, then rerun each managed installation with `--change-psk`. Existing agents with TLS configured in the main configuration file must already use the same identity and key; update their key files separately. A compromised host requires rotating the shared key everywhere.

The agent polls the local Open API on 13299 and console on 8080. External checks use ICMP and TCP 13000, 13299, 443, 8080 and 13292. Enable `{$KSCL.MOBILE}=1` for mobile alarms. Check `agent.ping=1`, `kscl.get.readiness=1` and `kscl.get.pending=0`. See `kscl/CERTIFICATES.md` and `grafana/README.md` in the ZIP. The event cache is bounded to 32 MiB, 50,000 rows and seven days; it is not a SIEM or a delivery guarantee. The agent buffer is separate. Protect access to history: some readings contain usernames, network addresses and paths.

## Maintainers

Run `python3 -B -m unittest discover -s tests`, then `python3 -B tools/build.py`. Publish the ZIP and `dist/SHA256SUMS` as release assets. Only `dist/community/Applications/` is intended for a [Community Templates](https://github.com/zabbix/community-templates) pull request. It contains one English YAML, instructions and the corresponding agent sources. It is not included in the user ZIP.

See [Contributing](CONTRIBUTING.md) for build dependencies and the publication checklist. [Release notes](CHANGELOG.md) · [MIT license](LICENSE).
