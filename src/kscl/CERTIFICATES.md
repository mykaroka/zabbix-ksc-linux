# KSCL certificate rotation

With the default `/var/opt/kaspersky/klnagent_srv/1093/cert/klserver.cer`, the hybrid installer enables
`kscl-cert-sync.timer`. It runs a root oneshot two minutes after boot and
every five minutes thereafter. If enabled later in the boot, it can run
immediately. No agent or Kaspersky restart is needed.

The authority is the local root-managed file, not the network. Supply a PEM
chain (leaf first, including its trust anchor), no keys or other objects,
at most 256 KiB. The source, destination and their parent directories must
be root-owned without symlinks or world write permission. Group writes are
allowed only for trusted `kladmins` on this exact source path starting at
`klnagent_srv`. Each component is opened relative to a pinned directory
descriptor without following links. Other paths must not be group writable. A missing
destination file can be created; its directory must already exist.

The service checks TLS against only this chain at `127.0.0.1:13299` and
requires an exact DER match to the first certificate instead of a hostname
match. It sends no API credentials. On success it atomically refreshes
the collector trust material (`root:zabbix`, `0640`) only if needed.
If the file and the listener rotate at different times, verification fails,
the previous trust material stays in place and the timer retries. Monitoring may fail until
both agree. Never fetch a replacement trust anchor from the listener.

```sh
sudo systemctl start kscl-cert-sync.service
systemctl show kscl-cert-sync.service -p Result -p ExecMainStatus
systemctl list-timers kscl-cert-sync.timer
sudo journalctl -u kscl-cert-sync.service -n 20
```

An inactive oneshot with `Result=success` is normal. To pause automation,
disable the timer with `sudo systemctl disable --now kscl-cert-sync.timer`.
This does not remove the installed units or stop a running oneshot.

Custom `--certificate` paths follow the same trust and permission checks
but are copied only at install time. Before switching to a custom source,
disable the timer, stop the oneshot, remove its `.service` and `.timer` from
`/etc/systemd/system/` and `/usr/local/libexec/kscl-monitor/cert_sync.py`,
then run `sudo systemctl daemon-reload`. The installer refuses the switch
while those files remain.

Packaging: include `cert_sync.py` at the zipapp root alongside `poll.py`.
The service and timer definitions are embedded in that module.
