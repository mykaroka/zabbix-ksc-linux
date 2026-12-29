# KSCL Linux by Agent 2 hybrid

Maintained by [mykaroka](https://github.com/mykaroka/zabbix-ksc-linux). This directory is self-contained. The [upstream releases](https://github.com/mykaroka/zabbix-ksc-linux/releases) also include ready-to-run installers, Russian translations and Grafana dashboards. No additional download is required to build from this directory.

Tested with Kaspersky Security Center Linux 15.1.0.12199 and 16.0.0.254 on Astra Linux, Zabbix Server and Agent 2 7.0.10. Requires systemd, Python 3.9+ with SQLite and OpenSSL. No code is installed on managed endpoints. The template uses local active checks, dependent metrics and external ICMP, TCP and HTTPS checks. Enable fping on the poller. No external scripts on the Zabbix server are required.

Import `template_kscl_hybrid.yaml`. Under Administration → General → Autoregistration configure PSK only, identity `kscl-enrollment` and one shared key (`openssl rand -hex 32`). Create group `KSCL`. Configure an autoregistration action for metadata containing `KSCL-LINUX`: add host, add to `KSCL`, link `KSCL Linux by Agent 2 hybrid`.

The installer and timer use the Administration Server public certificate at `/var/opt/kaspersky/klnagent_srv/1093/cert/klserver.cer`, not the Web Console certificate. Verify the fingerprint independently. Do not change vendor permissions or add `zabbix` to `kladmins`.

In the upstream project run `python3 tools/build.py` from the repository root first, then enter `dist/community/Applications/Anti-Virus/template_kscl_hybrid/7.0/`. In the Community Templates checkout use the version directory directly. Build from trusted sources only:

```sh
python3 -m zipapp files -o install-kscl.pyz
sudo python3 -I install-kscl.pyz --host kscl.example.org --server zabbix.example.org
```

Run the installer on the KSCL server. Supply the internal `zabbix-monitor` password (read-only `FUNC_AREA_COMMON` and `FUNC_AREA_GLOPER_SRV` at Administration Server scope). Only if the account does not exist, add `--create-user ADMIN` to provision it with an internal KSC administrator. Review scripts first. The installer can install the agent from configured repositories, includes a single `agent.conf` with KSCL UserParameters, writes a systemd drop-in, restarts the system agent and enables certificate synchronization. Keep one `HostMetadata` string containing `KSCL-LINUX`. Existing agent settings must be compatible with the requested hostname, server and PSK. It does not restart KSC.

Use a unique resolvable FQDN and enter the same shared PSK on each KSCL server. To rotate, change the key in global autoregistration, all existing host encryption settings and every agent (`--change-psk`). Allow active connections to TCP 10051. External checks use `{HOST.HOST}`; local checks use loopback. The console login form defaults to HTTPS 8080. `{$KSCL.MOBILE}=1` enables mobile port 13292 alarms. Disable optional alarms using `{$KSCL.PORT:"443"}=0` or `{$KSCL.SERVICE:"unit"}=0`. Add extra service names and ports in `/etc/zabbix/kscl-monitor/objects.json` and rerun the installer to synchronize the allowlist.

Expect `agent.ping=1`, `kscl.get.readiness=1`, `kscl.get.pending=0` after startup. Check the agent logs and `systemctl status kscl-cert-sync.timer` on errors. Restrict access to history: selected readings can include usernames, hostnames and file paths. `files/checks.json` is an internal allowlist, not another import template.

## Metrics and alerts

The template has no parent template dependencies or mandatory per-host macros. The technical host name must resolve from the poller. Leave `{$KSCL.INTERVAL}` and `{$KSCL.PULSE}` at 10s for the default schedule. `{$KSCL.NODATA}` defaults to 2m and `{$KSCL.BOOT.GRACE}` to 90 seconds. `{$KSCL.WEB.PORT}` defaults to 8080. The optional `kaspersky_web_redirect` service alarm is off unless explicitly enabled.

| Check | What it tells you |
|---|---|
| `agent.ping`, `system.uptime`, ICMP, TCP | Distinguish host outages, missing agent data and external port failures. |
| `systemd.unit.info`, `net.tcp.port` | Local service state and listeners. Alerts distinguish a stopped service from a closed port. |
| `kscl.server.*`, `kscl.web.*`, `kscl.remote.login` | API health, synchronization, console availability and certificate dates. |
| `kscl.fleet.*`, `kscl.nodes.*` | Device counts, OS distribution, agent connectivity, real-time protection and database freshness. |
| `kscl.jobs.*`, `kscl.keys.*`, `kscl.licenses.*` | Task results, update and backup success times, license usage and expiry. |
| `kscl.events.*`, `kscl.details.*`, `kscl.attacks.*`, `kscl.logins.*`, `kscl.week.*`, `kscl.totals.*` | Rolling counts and bounded detail snapshots. Do not sum overlapping windows. |
| `kscl.get.readiness`, `kscl.get.pending`, `kscl.get.retries`, `kscl.archive.*` | Detect prolonged API warm-up and stalled archive processing. |

The five discovery rules cover optional ports and services, tasks, license keys and selected devices. The ten native dashboard pages require no Grafana installation.
