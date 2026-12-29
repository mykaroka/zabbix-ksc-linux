# Changelog

## 2.1.1

Initial public release. Download **`zabbix-ksc-linux-2.1.1.zip`** and verify it with `SHA256SUMS`. The automatic GitHub source archives do not include the ready-to-run installers.

### Monitoring

- Hybrid monitoring for Kaspersky Security Center Linux 15.1 and 16.0 with Zabbix 7.0 LTS.
- Active Agent 2 checks with shared TLS PSK autoregistration, local Open API polling and independent network probes.
- Service and port discovery, API readiness and retry scheduling, bounded event cache and local certificate synchronization.
- English and Russian templates with 245 items, 41 triggers, 5 discovery rules and 10 dashboard pages.

### Optional Grafana integration

- Two editable dashboards with per-server diagnostics and partial-source coverage. No Grafana API token required.
- Automatic setup targets Grafana 11 with SQLite and systemd on the Zabbix PostgreSQL host. Importing missing dashboards restarts Grafana once. Run `sudo python3 -I install-grafana.pyz --language en --check` first.
- Use `--sql-only` and manual dashboard import for other deployments or to avoid restarting Grafana.
