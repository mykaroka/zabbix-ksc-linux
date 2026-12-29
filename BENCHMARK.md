# Collector benchmark, version 2.1.1

Run from the repository root with `python3 -B tests/benchmark.py --repeat 3`. Python standard library only, no network access and no credentials. The benchmark replaces HTTP transport with a synthetic data source, exercises the real API response decoder, iterator cleanup, collector logic, telemetry and JSON serialization. It verifies counts and repeatability and rejects oversized queries before downloading excess pages.

## Reference run

Linux x86-64, Python 3.10, five worker processes, three rounds per scenario. For 20 simulated servers each percentile uses 60 observations. The single-server series has only three observations. A run per server covers `fleet`, `events`, `attacks`, `week`, `details` and `logins` in sequence. Response sizes are decimal MB per simulated server for these six checks together, not hourly or daily bandwidth.

| Servers | Devices per server | p50 per server | p95 per server | Mean group wall time | JSON per server |
|---:|---:|---:|---:|---:|---:|
| 1 | 1,000 | 10.05 ms | 11.20 ms | 0.010 s | 0.42 MB |
| 1 | 10,000 | 73.24 ms | 75.30 ms | 0.074 s | 3.73 MB |
| 1 | 50,000 | 352.00 ms | 352.32 ms | 0.352 s | 18.48 MB |
| 20 | 1,000 | 12.88 ms | 17.01 ms | 0.061 s | 0.42 MB |
| 20 | 10,000 | 81.30 ms | 99.34 ms | 0.385 s | 3.73 MB |
| 20 | 50,000 | 408.00 ms | 490.33 ms | 1.901 s | 18.48 MB |

The mass scenario uses 25,000 rows per event, attack, outcome and login query, 100,000 weekly attack rows, without the fleet pass. For 20 servers the mean round was 2.756 s and p95 per server 736.94 ms. Oversized queries and long UTF-8 paths were tested separately. This is a stress scenario, not expected incident prevalence.

## Interpretation

The 50,000-device inventory generated 14.57 MB of simulated API responses across 106 calls, but its `fleet` result was only 563 bytes in this scenario. The agent queries KSC on loopback. The table shows API response volume, **not** traffic from the agent to Zabbix. The actual result size depends on selected devices and detail snapshots.

These tests include synthetic response generation but exclude TLS, KSC database processing, process startup, Zabbix queues and Grafana rendering. They are not a capacity guarantee. Check `*.collector.ms`, request counts, partial results and last success on real systems. Tune `schedule.json` for the local API load and verify the agent timeout before rollout. Do not interpret a failed poll as zero threats.
