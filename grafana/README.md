# Editable Grafana dashboards

Grafana reads restricted views in the **Zabbix** PostgreSQL database, not the Kaspersky database. Enabled hosts in the `KSCL` group with `kscl.server.ok` appear automatically. The source count shows contributing/selected hosts; missing readings are not zero. Dashboard filters are not access controls. Restrict access to the datasource, including event details.

## Automatic setup

Copy only `grafana/install-grafana.pyz` to the database host. Run it from a trusted directory, even a private home directory. No service account, HTTP API token, Grafana URL or extra copies are needed. Requires Linux, Python 3.9+ with SQLite, systemd, local Grafana 11 with SQLite and organization ID 1, PostgreSQL-backed Zabbix 7.0 and `psql` with peer access as `postgres`. Tested on Grafana 11.5.7 and PostgreSQL 15.14. Back up both databases before installation.

```sh
sudo python3 -I install-grafana.pyz --language en --check
sudo python3 -I install-grafana.pyz --language en
```

`--check` reads service, SQLite metadata and PostgreSQL state without creating objects or restarting services. It is not a connectivity test for an existing datasource. Defaults: `--grafana-db /var/lib/grafana/grafana.db`, `--provisioning /etc/grafana/provisioning`, `--service grafana-server.service`, `--database zabbix`, `--pg-socket /var/run/postgresql`, `--pg-port 5432`, `--db-host 127.0.0.1`. Use the actual provisioning path and database. Use `--db-host localhost` if this matches the existing datasource. The automatic mode is loopback-only. Use `--sslmode verify-full` if required and configure trust for both clients.

The installer opens the archive as root, runs `psql` as `postgres` and reads SQLite metadata as `grafana` without writing to it. For new installations it creates the restricted SQL role and schema and tests TCP access. For missing dashboards it writes temporary manifests and **restarts Grafana once**, which also reloads other configured providers. Schedule a maintenance window. It removes the JSON while the provider is active with `disableDeletion: true`, waits for Grafana to detach both dashboards and removes the manifests. The empty `kscl-once/` directory serves the running file watcher; leave it empty.

After setup, edit and save normally in Grafana. Existing UIDs are preserved even after renaming. A complete setup requires no restart on rerun. Missing dashboards are restored from the bundle. The language flag (`ru` by default, or `en`) applies to newly imported dashboards and new SQL diagnostics, not existing dashboards or the Grafana UI. Problem titles come from Zabbix. Export customizations before deliberately replacing dashboards via manual import.

## No provisioning or restart

For remote Grafana, a non-SQLite Grafana backend or manual UI import, run this only on the Zabbix PostgreSQL host:

```sh
sudo python3 -I install-grafana.pyz --sql-only --language en
```

For a new role, enter a strong password twice. Existing credentials are never rotated. Alternatively, run `sudo -u postgres psql -X -d zabbix -v ON_ERROR_STOP=1 < kscl.sql` once, then `\password gf_kscl` in psql. Do not use both methods. For Russian, use `kscl.ru.sql` and `.ru.json` dashboards.

1. In **Connections → Data sources** add PostgreSQL using `gf_kscl`, the Zabbix database and at most three connections. Restrict network access and verify TLS for remote connections. Click **Save & test**.
2. In **Dashboards → Import** upload `kscl-details.json` then `kscl-overview.json` and select the same datasource. Keep UIDs `kscl-details` and `kscl-fleet`. Links assume Grafana hosted at `/`.

## Recovery

The installer refuses conflicting provisioning files or incomplete SQL/source configuration. There is no cross-service transaction. On Astra Linux ensure mandatory access attributes allow `gf_kscl` to connect. Do not disable OS security controls. If the SQL role and schema were created but no datasource exists, correct database access, set the password with `\password gf_kscl`, and add the source manually before retrying. For interrupted imports check `journalctl -u grafana-server` and any leftover `kscl-once.yaml` files (the datasource file may contain credentials). Do not remove a provider while dashboards are still bound to it. Verify service status and datasource connectivity after recovery.
