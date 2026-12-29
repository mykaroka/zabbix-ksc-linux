#!/usr/bin/env python3
"""Offline KSCL benchmark: python3 tests/benchmark.py [--repeat 3].

Each worker runs one synthetic server's checks in sequence. Timings include
page generation, JSON in both directions and output encoding, not TLS or SQL.
Per-check bytes and calls are per server; wall time covers the whole batch.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import perf_counter


sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('kscl', Path(__file__).resolve().parents[1] / 'src/kscl/kscl.py')
kscl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kscl)

NOW = 1767225600  # 2026-01-01 UTC
SECTIONS = ('fleet', 'events', 'attacks', 'week', 'details', 'logins')
KINDS = ('VIRUS_FOUND', 'VIRUS_FOUND_BY_KSN', 'OBJECT_CURED', 'OBJECT_DELETED',
         'OBJECT_QUARANTINED', 'OBJECT_NOTCURED', 'SUSPICIOUS_OBJECT_FOUND',
         'ATTACK_DETECTED', 'PLC_ATTACK_DETECTED', 'SYNTHETIC_ERROR')


def check(condition, context):
    if not condition:
        raise AssertionError(context)


def typed(kind, value):
    return {'type': kind, 'value': value}


def host(i):
    return dict(KLHST_WKS_HOSTNAME=f'uid-{i:06}', KLHST_WKS_DN=f'node-{i:06}.invalid',
                KLHST_WKS_STATUS=(13, 13, 5, 1, 4)[i % 5],
                KLHST_WKS_STATUS_ID=(0, 1, 2, 0, 0)[i % 5],
                KLHST_WKS_UNCURED_COUNT=int(i % 5 == 1),
                KLHST_WKS_RTP_STATE=1 if i % 5 == 1 else 4,
                KLHST_WKS_LAST_NAGENT_CONNECTED=typed('datetime', (
                    '2025-12-31T23:59:00Z', '2025-12-31T23:58:00Z',
                    '2025-12-30T00:00:00Z', '2025-12-01T00:00:00Z',
                    '2025-12-01T00:00:00Z')[i % 5]),
                KLHST_WKS_RTP_AV_BASES_TIME=typed('datetime', '2025-12-01T00:00:00Z'
                                                 if i % 5 == 1 else '2025-12-31T00:00:00Z'))


class Transport:
    """In-memory HTTP request/response pair; only materialize requested pages."""
    sock = True
    status = 200

    def __init__(self, n, count, wide):
        self.n, self.count, self.wide = n, count, wide
        self.calls = self.size = 0
        self.active = None

    def request(self, verb, path, body, headers):
        self.calls += 1
        self.reply = self.dispatch(path.split('/')[-1], json.loads(body))

    def getresponse(self):
        return self

    def read(self):
        raw = json.dumps(self.reply, ensure_ascii=False, separators=(',', ':')).encode()
        self.size += len(raw)
        self.reply = None
        return raw

    def event(self, i):
        stream = self.active
        if stream == 'logins':
            return dict(event_db_id=i+1, rise_time=typed('datetime', '2025-12-31T23:59:00Z'),
                        GNRL_EA_PARAM_3='Monitor' if i % 2 else 'operator')
        device = (i // 10 if stream == 'events' else i) % self.n
        uid = f'uid-{device:06}'
        row = dict(hostname=uid, host_id=device + 1)
        if stream == 'week':
            return row
        action = stream == 'actions'
        row['rise_time'] = typed('datetime', '2025-12-31T23:59:59Z' if action else '2025-12-31T23:59:00Z')
        if stream == 'events':
            row.update(event_type='GNRL_EV_' + KINDS[i % 10], GNRL_EA_SEVERITY=3 + i % 2,
                       GNRL_EA_PARAM_8=60 + i % 2)
            return row
        row.update(event_db_id=self.count * (1 + action) - i, hostdn=f'node-{device:06}.invalid')
        if stream == 'attacks':
            row.update(event_type='GNRL_EV_' + KINDS[7 + i % 2], GNRL_EA_PARAM_1='Synthetic',
                       GNRL_EA_PARAM_2='TCP', GNRL_EA_PARAM_3='192.0.2.1',
                       GNRL_EA_PARAM_4=443, GNRL_EA_PARAM_5='')
        else:
            row.update(GNRL_EA_PARAM_6=f'object-{i}', GNRL_EA_DESCRIPTION='Detected object type: Synthetic')
            if action:
                row['event_type'] = 'GNRL_EV_OBJECT_CURED'
            else:
                row.update(event_type='GNRL_EV_VIRUS_FOUND', GNRL_EA_PARAM_8=60,
                           GNRL_EA_PARAM_2='/synthetic/' + ('\u754c' * 1100 if self.wide else str(i)),
                           GNRL_EA_PARAM_5='Synthetic')
        return row

    def dispatch(self, method, p):
        if method == 'HostGroup.GetHostInfo':
            return {'PxgRetVal': {'KLHST_WKS_IP_LONG': 0xc0000202}}  # TEST-NET-1
        if method == 'HostGroup.FindHosts':
            check(self.active is None, method)
            self.active = 'hosts'
            self.host_fields = p['vecFieldsToReturn']
            self.offset = 0
            counts = {'(KLHST_WKS_FROM_UNASSIGNED=false)': self.n,
                      '(KLHST_WKS_FROM_UNASSIGNED=true)': self.n // 100,
                      '(&(KLHST_WKS_FROM_UNASSIGNED=false)(KLHST_WKS_PRODUCT_NAME="kesl"))': self.n * 4 // 5}
            return dict(strAccessor=self.active, PxgRetVal=counts[p['wstrFilter']])
        if method == 'EventProcessingFactory.CreateEventProcessing2':
            check(self.active is None, method)
            condition = p['pFilter']['KLEVP_RFC2254_FILTER']
            if condition == kscl.ATTACK_FILTER:
                self.active = 'attacks' if 'event_type' in p['vecFieldsToReturn'] else 'week'
            elif condition == kscl.EVENT_FILTER:
                self.active = 'events'
            elif condition == kscl.DETECTION_FILTER:
                self.active = 'details'
            elif 'KLAUD_EV_SERVERCONNECT' in condition:
                self.active = 'logins'
            else:
                check('GNRL_EV_OBJECT_CURED' in condition, condition)
                self.active = 'actions'
            self.offset = 0
            return dict(strIteratorId=self.active)
        check(self.active and self.active == p.get('strIteratorId', p.get('strAccessor')), method)
        if method in ('ChunkAccessor.Release', 'EventProcessing.ReleaseIterator'):
            self.active = None
            return {}
        if method == 'EventProcessing.GetRecordCount':
            return dict(PxgRetVal=self.count)
        start = p['nStart']
        check(start == self.offset, (method, start, self.offset))
        if method == 'ChunkAccessor.GetItemsChunk':
            self.offset = min(start + p['nCount'], self.n)
            rows = [typed('params', {k:v for k,v in host(i).items() if k in self.host_fields}) for i in range(start, self.offset)]
            return {'pChunk': {'KLCSP_ITERATOR_ARRAY': rows}}
        check(method == 'EventProcessing.GetRecordRange', method)
        self.offset = p['nEnd'] + 1  # Inclusive on KSC 15.1.
        check(start < self.offset <= self.count, p)
        rows = [typed('params', self.event(i)) for i in range(start, self.offset)]
        return {'pParamsEvents': {'KLEVP_EVENT_RANGE_ARRAY': rows}}


def validate(section, result, n, count, wide):
    if section == 'fleet':
        k = n // 5
        expected = dict(grouped=n, visible=4*k, managed=4*k, online=2*k, critical=k, warning=k,
                        stale=k, unprotected=k, unknown_rtp=0, unknown_bases=0, uncured=k,
                        visible_no_agent=k, visible_inactive=k, contacted_1d=2*k, contacted_7d=3*k,
                        stale_pct=50, unprotected_pct=50, kesl=4*k, unassigned=n//100, nodes={})
    elif section == 'events':
        k = count // 10
        expected = dict(critical=5*k, errors=5*k, found=2*k, virus=k, trojan=k, cured=k,
                        deleted=k, quarantined=k, notcured=k, suspicious=k, attack=2*k,
                        affected=min(k, n), attacked=min(k, n), other=0)
        check(sum(result[x] for x in kscl.DETECTIONS.values()) == 2*k, result)
    elif section == 'logins':
        check(all(r['user']=='operator' for r in result['rows']), 'monitor account not filtered')
        expected = dict(count=(count+1)//2, omitted=max(0,(count+1)//2-200))
    elif section == 'details':
        rows = result['rows']
        if wide:
            check(0 < len(rows) < 40 and len(json.dumps(rows, ensure_ascii=False).encode()) <= 56000, len(rows))
        else:
            check(len(rows) == 40, len(rows))
        check(all(r['outcome'] == kscl.OUTCOMES['GNRL_EV_OBJECT_CURED'] for r in rows), 'outcomes')
        expected = dict(omitted=count-len(rows))
    else:
        expected = dict(count=count, devices=min(count, n))
        if section == 'attacks':
            check(len(result['rows']) == 40, 'attack rows')
    for key, value in expected.items():
        check(result[key] == value, (section, key, result[key], value))


def run(case):
    n, mode = case
    daily = n // 20 + 1
    counts = dict(fleet=n, events=n//10+10, attacks=daily, week=7*daily, details=daily, logins=200)
    samples = {}
    sections = SECTIONS if mode == 'normal' else SECTIONS[1:]
    for section in ('details',) if mode == 'wide' else sections:
        limit = 100000 if section == 'week' else 25000
        over = mode == 'over'
        count = limit + int(over) if mode in ('mass', 'over') else counts[section]
        conn = Transport(n, count, mode == 'wide')
        api = object.__new__(kscl.API)  # Never initialize a connection or read a profile.
        api.stats = kscl.counters()
        api.conn, api.headers = conn, {}
        start = perf_counter()
        try:
            result = kscl.CHECKS[section](api, NOW, {'user':'monitor'})
        except RuntimeError as exc:
            if not over or str(exc) != 'Event limit exceeded':
                raise
            result = dict(ok=0, error=str(exc))
        else:
            check(not over, (section, 'limit ignored'))
            result.update(ok=1, error='')
        output = json.dumps(result, ensure_ascii=False).encode()
        elapsed = perf_counter() - start
        check(conn.active is None and len(output) <= 60000, (section, conn.active, len(output)))
        check(api.stats['requests']==conn.calls and api.stats['bytes']==conn.size, 'collector counters')
        if over:
            check(conn.calls == (7 if section == 'details' else 3), (section, conn.calls))
        else:
            validate(section, result, n, count, conn.wide)
        samples[section] = elapsed, conn.calls, conn.size, len(output), hashlib.sha256(output).digest()
    return samples


def benchmark(pool, servers, case, repeat):
    times = {}
    reference = {}
    walls = []
    for _ in range(repeat):
        start = perf_counter()
        batch = [run(case)] if servers == 1 else list(pool.map(run, [case] * servers))
        walls.append(perf_counter() - start)
        for samples in batch:
            for section, (elapsed, *signature) in samples.items():
                check(reference.setdefault(section, signature) == signature, (case, section, 'not repeatable'))
                times.setdefault(section, []).append(elapsed)
            times.setdefault('total', []).append(sum(v[0] for v in samples.values()))
    print(f'{case[1]} devices={case[0]} servers={servers} samples={repeat*servers} '
          f'wall_s/round={statistics.mean(walls):.3f} wall_s/all={sum(walls):.3f}')
    print('section    p50_ms    p95_ms    max_ms   calls    reply_B    out_B')
    reference['total'] = [sum(values) for values in zip(*(v[:3] for v in reference.values()))]
    for key, values in times.items():
        p95 = sorted(values)[math.ceil(.95 * len(values)) - 1]
        calls, size, out = reference[key][:3]
        print(f'{key:8} {statistics.median(values)*1000:8.2f} {p95*1000:9.2f} {max(values)*1000:9.2f}'
              f' {calls:7} {size:10} {out:8}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repeat', type=int, default=3)
    args = parser.parse_args()
    if args.repeat < 2:
        parser.error('--repeat must be at least 2')
    started = perf_counter()
    with ProcessPoolExecutor(max_workers=5) as pool:
        for servers in (1, 20):
            for n in (1000, 10000, 50000):
                benchmark(pool, servers, (n, 'normal'), args.repeat)
            for mode in ('mass', 'over', 'wide'):
                benchmark(pool, servers, (50000, mode), args.repeat)
    print(f'PASS total_s={perf_counter()-started:.3f}')
