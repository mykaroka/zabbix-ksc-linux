# Security policy

## Reporting a vulnerability

Do not post credentials, private keys, screenshots of real systems, database exports or exploit details in public issues. Use [GitHub private vulnerability reporting](https://github.com/mykaroka/zabbix-ksc-linux/security/advisories/new) when enabled. If unavailable, open an issue requesting a private contact channel **without details**. Include the affected version, platform, expected behaviour, impact and a minimal redacted reproduction in the private report.

## Deployment boundaries

- Review the installer sources before running them with privileges. Verify the release checksum. A checksum downloaded next to a ZIP detects corruption; it is not a release signature.
- The KSCL installer configures and restarts the system Agent 2. It can install packages from your configured repositories. Only `--create-user` requests changes to KSC accounts and roles. Use a dedicated internal KSC account with Basic and Global server operations **read** access at server scope. Never use an administrator for polling.
- Autoregistration settings are global. The PSK is shared, not supplied by the project. Anyone who obtains it may impersonate agents using it. Restrict TCP 10051 and enrollment to trusted networks. Metadata is a selector, not an authenticator. On compromise, rotate the key in global autoregistration, existing host encryption settings and all affected agents. See [rotation instructions](AUTOREGISTRATION.md).
- Treat the `zabbix` service account as trusted. Keep API profiles and PSK files readable only by root and the service. Do not upload them, local SQLite files or system configuration to Git or issue trackers. Never put passwords in shell arguments. Protect backups.
- The local API uses the trusted public KSC certificate chain and exact leaf matching. On the standard Kaspersky path, `kladmins` is a trusted administrative group with write access. Restrict membership. The timer never bootstraps trust from the network. Anonymous availability checks of the login form do not authenticate users or establish certificate trust.
- Restrict Zabbix history, Grafana and the PostgreSQL datasource to authorized viewers. Detail snapshots may contain usernames, addresses, hostnames and file paths. Dashboard filters are not authorization boundaries. Use the restricted `gf_kscl` role, never a database owner, for Grafana. Follow the OS mandatory access policy and use verified TLS for remote databases.
- The local Grafana installer needs root, not an API token. Run a trusted archive with `python3 -I`. The one-time datasource manifest contains a generated password while importing (`0640 root:grafana`). Exclude temporary provisioning files from backups and watch for leftovers after an interrupted install. If the password may have leaked, rotate it in PostgreSQL and the Grafana datasource. Use `--sql-only` to avoid writing Grafana files.
