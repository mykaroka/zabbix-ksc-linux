import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/kscl'))
import kscl


class TestKSCL(unittest.TestCase):
    now = kscl.epoch('2026-12-01T00:00:00Z')

    def test_monitoring_logins_excluded(self):
        def api(method,**params):
            self.assertEqual(params['vecFieldsToReturn'],['event_db_id','rise_time','GNRL_EA_PARAM_3'])
            self.assertIn('(!(GNRL_EA_PARAM_3="monitor"))',params['pFilter']['KLEVP_RFC2254_FILTER'])
            return {}
        rows = [dict(event_db_id=n,rise_time='2026-11-30T23:59:00Z',GNRL_EA_PARAM_3=u)
                for n,u in enumerate(['MONITOR','domain\\bot','alice','monitor-ops','',None])]
        with patch.object(kscl,'records',return_value=rows):
            data=kscl.logins(api,self.now,dict(user='monitor', monitoring_users=['DOMAIN\\bot']))
        self.assertEqual([x['user'] for x in data['rows']],['alice','monitor-ops'])
        self.assertEqual(data['count'],2)

    def test_failed_self_check(self):
        with patch.object(Path,'read_text',return_value='{}'):
            result=kscl.run(['check','fleet'])
        self.assertEqual((result['ok'],result['collector']['partial']),(0,1))
        self.assertNotIn('last_success',result['collector'])

    def test_empty_password_never_connects(self):
        with patch.object(kscl, 'API') as client:
            with self.assertRaisesRegex(RuntimeError, 'Missing monitoring credentials'):
                kscl.collect(dict(user='monitor', password=''), 'server')
            client.assert_not_called()

    def test_inclusive_ranges(self):
        ranges = []
        def api(method, **args):
            if method.endswith('GetRecordCount'): return {'PxgRetVal':501}
            if method.endswith('GetRecordRange'):
                lo,hi = args['nStart'],args['nEnd']
                ranges.append((lo,hi))
                return {'pParamsEvents':{'KLEVP_EVENT_RANGE_ARRAY':range(lo,hi+1)}}
        self.assertEqual(list(kscl.records(api,{'strIteratorId':'id'},501)),list(range(501)))
        self.assertEqual(ranges,[(0,499),(500,500)])

    def test_independent_totals(self):
        starts, released = [], []
        def api(method, **args):
            if method.endswith('CreateEventProcessing2'):
                starts.append(kscl.epoch(args['pFilter']['KLEVP_EVENT_RISE_TIME_LEAST']['value']))
                return {'strIteratorId':str(len(starts))}
            if method.endswith('GetRecordCount'): return {'PxgRetVal':len(starts)}
            if method.endswith('ReleaseIterator'): released.append(args['strIteratorId'])
        self.assertEqual(kscl.totals(api,self.now,{}),dict(found_1d=1,found_7d=2,found_30d=3))
        self.assertEqual(starts,[self.now-86400*d for d in (1,7,30)])
        self.assertEqual(released,['1','2','3'])

    def test_default_tls_uses_system_ca(self):
        with patch.object(kscl.http.client,'HTTPSConnection') as factory:
            kscl.API(dict(host='kscl.example.org',user='monitor',password='dummy'))
            ctx=factory.call_args.kwargs['context']
            self.assertTrue(ctx.check_hostname)
            self.assertEqual(ctx.verify_mode,kscl.ssl.CERT_REQUIRED)

    def test_history_stops_after_latest_success(self):
        task = dict(TASK_NAME='DoUpdate', TASK_UNIQUE_ID='8', TASK_INFO_PARAMS={'DisplayName':'Update'})
        calls = []
        def api(method, **params):
            calls.append(method)
            if method == 'Tasks.ResetTasksIterator': return {'strTaskIteratorId':'tasks'}
            if method == 'Tasks.GetNextTask' and calls.count(method)==1: return {'pTaskData':task}
            if method == 'Tasks.GetTaskHistory':
                self.assertFalse(params['pSortFields'][0]['value']['Asc'])
                return {'strIteratorId':'history'}
            if method == 'EventProcessing.GetRecordCount': return {'PxgRetVal':90000}
            if method == 'EventProcessing.GetRecordRange':
                rows = [dict(event_type='KLPRCI_TaskState', task_new_state=4, rise_time='2026-12-01T00:00:00Z'),
                        dict(event_type='KLPRCI_TaskState', task_new_state=3, rise_time='2026-11-01T00:00:00Z')]
                return {'pParamsEvents':{'KLEVP_EVENT_RANGE_ARRAY': rows * 50}}
            return {}
        job = kscl.jobs(api,self.now,{})['jobs']['8']
        self.assertEqual((job['state'],job['success']), (4,self.now))
        self.assertEqual(calls.count('EventProcessing.GetRecordRange'),1)
        self.assertIn('EventProcessing.ReleaseIterator',calls)

    def test_pin_before_auth(self):
        cfg = dict(host='example.invalid', user='monitor', password='dummy', sha256='00'*32)
        with patch.object(kscl.http.client, 'HTTPSConnection') as factory:
            conn = factory.return_value
            conn.sock.getpeercert.return_value = b'leaf'
            with self.assertRaisesRegex(RuntimeError, 'mismatch'):
                kscl.collect(cfg, 'server')
            conn.request.assert_not_called()
            conn.close.assert_called_once()
            cfg['sha256'] = kscl.hashlib.sha256(b'leaf').digest().hex(':').upper()
            kscl.API(cfg)
            cfg['sha256'] = ''
            with self.assertRaisesRegex(RuntimeError, 'fingerprint'):
                kscl.API(cfg)

    def test_duration(self):
        self.assertEqual(list(map(kscl.duration, ['15m','3d','72h','60','1s'])), [900,259200,259200,60,1])
        for invalid in ('0','-1','15min','{$KSC.BAD}'):
            with self.assertRaises(RuntimeError):
                kscl.duration(invalid)

    def test_online_only(self):
        host = dict(STATUS=13, STATUS_ID=1, LAST_NAGENT_CONNECTED='2026-11-30T23:59:00Z',
                    RTP_STATE=1, RTP_AV_BASES_TIME='2026-11-27T00:00:00Z', DN='node',
                    HOSTNAME='id', UNCURED_COUNT=0)
        sample = [host, dict(host, STATUS=12), dict(host, STATUS=5),
                  dict(host, LAST_NAGENT_CONNECTED='2026-11-30T23:44:59Z'),
                  dict(host, RTP_STATE=4, RTP_AV_BASES_TIME='2026-11-28T00:00:00Z')]
        with patch.object(kscl, 'hosts', return_value=sample), patch.object(kscl,'host_count',side_effect=[4,0]):
            result = kscl.fleet(None, self.now, {})
        self.assertEqual((result['managed'], result['online']), (5, 2))
        self.assertEqual(result['visible_inactive'],2)
        self.assertEqual(result['visible_no_agent'],0)
        for key in ['stale', 'unprotected']:
            self.assertEqual((result[key], result[key+'_pct']), (1, 50))
        self.assertEqual(result['nodes'], {})

    def test_empty_fleet(self):
        with patch.object(kscl, 'hosts', return_value=[]), patch.object(kscl,'host_count',side_effect=[0,9]):
            result = kscl.fleet(None, self.now, {})
            self.assertEqual((result['stale_pct'],result['grouped'],result['unassigned']), (0,0,9))

    def test_os_distribution(self):
        host = dict(STATUS=0, STATUS_ID=0, LAST_NAGENT_CONNECTED=None, RTP_STATE=0,
                    RTP_AV_BASES_TIME=None, UNCURED_COUNT=0)
        rows = [dict(host, PTYPE=p) for p in [2,2,6,10,12,13,16,17,7,99,-1,None]] + [host]
        with patch.object(kscl,'hosts',return_value=rows), patch.object(kscl,'host_count',side_effect=[1,14]):
            result = kscl.fleet(None,self.now,{})
        counts = {k:v for k,v in result.items() if k.startswith('os_')}
        self.assertEqual(counts,dict(os_windows=2,os_linux=1,os_macos=1,os_android=1,os_ios=1,
                                     os_kaspersky=1,os_aurora=1,os_other=2,os_unknown=3))
        self.assertEqual(sum(counts.values()),result['grouped'])

    def test_keys(self):
        key = dict(KLLIC_SERIAL='REDACTED-001234', KLLIC_KEY_TYPE=1, KLLIC_PROD_NAME='Product',
                   KLLIC_NHOSTS_ASCURRENT=1, KLLIC_NEAREST_EXPIRATION_DATE='2026-12-01T00:00:00Z',
                   KLLIC_LIMIT_DATE='2027-01-01T00:00:00Z')
        def info(**kw):
            return kscl.license_info(dict(key, **kw))[1]
        self.assertEqual(info()['expiry'], self.now)
        self.assertNotIn(key['KLLIC_SERIAL'], str(info()))
        for kind in [2, 3, 4]:
            self.assertFalse(info(KLLIC_KEY_TYPE=kind)['eligible'])
        self.assertFalse(info(KLLIC_NHOSTS_ASCURRENT=0, KLLIC_USED_BY_ADM_SRV=1)['eligible'])
        self.assertTrue(info(KLLIC_NHOSTS_ASCURRENT=0, KLLIC_USED_BY_ADM_SRV=0)['eligible'])
        self.assertEqual(info(KLLIC_KEY_TYPE=6, KLLIC_SUBSCRINFO_ENDDATETYPE=1)['expiry'], 0)

    def test_outbreak(self):
        event = dict(event_type='GNRL_EV_VIRUS_FOUND', GNRL_EA_SEVERITY=4, GNRL_EA_PARAM_8='61',
                     rise_time='2026-11-30T23:59:00Z', host_id=1)
        rows = [event, event, dict(event, host_id=2, GNRL_EA_PARAM_8='64'),
                dict(event, host_id=3, rise_time='2026-11-30T23:49:00Z')]
        with patch.object(kscl, 'records', return_value=rows):
            result = kscl.events(lambda *a, **kw: {}, self.now, {})
        self.assertEqual([result[k] for k in ('found','affected','trojan','worm')], [3,2,2,1])

    def test_attacked_devices(self):
        event = dict(event_type='GNRL_EV_ATTACK_DETECTED', GNRL_EA_SEVERITY=4,
                     rise_time='2026-11-30T23:59:00Z', host_id=1)
        rows = [event, event, dict(event,host_id=2), dict(event,host_id=0),
                dict(event,host_id=3,rise_time='2026-11-30T23:40:00Z')]
        with patch.object(kscl,'records',return_value=rows):
            result = kscl.events(lambda *a, **kw: {}, self.now, {})
        self.assertEqual((result['attack'],result['attacked'],result['found']), (4,2,0))

    def test_detection_details(self):
        self.assertEqual(kscl.collect({'detection_details':False}, 'details')['rows'], [])
        row = dict(event_db_id=42, hostname='unique', hostdn='client', rise_time='2026-11-30T23:59:00Z',
                   GNRL_EA_PARAM_2='/tmp/test.txt', GNRL_EA_PARAM_5='EICAR-Test-File',
                   GNRL_EA_DESCRIPTION='Тип обнаруженного объекта: Virware; User: private;')
        def api(method, **params):
            if method.endswith('CreateEventProcessing2'): return {'strIteratorId':'it'}
            if method.endswith('GetRecordCount'): return {'PxgRetVal':1}
            if method.endswith('GetRecordRange'): return {'pParamsEvents':{'KLEVP_EVENT_RANGE_ARRAY':[row]}}
            if method.endswith('GetHostInfo'):
                self.assertEqual(params['strHostName'],'unique')
                return {'PxgRetVal':{'KLHST_WKS_IP_LONG':0xc0000201}}
        result = kscl.details(api,self.now,{})
        self.assertEqual(result['rows'][0],dict(id='42',ts=self.now-60,host='client',ip='192.0.2.1',
                          path='/tmp/test.txt',detection='EICAR-Test-File',kind='Virware',outcome='Нет подтверждения'))

    def test_status_flags(self):
        host = dict(STATUS=29, STATUS_ID=0, LAST_NAGENT_CONNECTED='2026-11-30T23:58:00Z',
                    RTP_STATE=4, RTP_AV_BASES_TIME='2026-11-30T12:00:00Z', DN='pc', UNCURED_COUNT=0)
        with patch.object(kscl,'hosts',return_value=[host,dict(host,STATUS=1,LAST_NAGENT_CONNECTED=None)]), patch.object(kscl,'host_count',side_effect=[1,0]):
            data=kscl.fleet(None,self.now,{})
        self.assertEqual([data[k] for k in ('grouped','visible','managed','online')],[2,2,1,1])

    def test_inventory_and_contact_windows(self):
        host=dict(STATUS_ID=0,RTP_STATE=0,RTP_AV_BASES_TIME=None,DN='pc',UNCURED_COUNT=0,LAST_NAGENT_CONNECTED=None)
        rows=[dict(host,STATUS=13,LAST_NAGENT_CONNECTED='2026-11-30T23:59:00Z'),
              dict(host,STATUS=4,LAST_NAGENT_CONNECTED='2026-11-30T00:00:00Z'),
              dict(host,STATUS=4,LAST_NAGENT_CONNECTED='2026-11-24T00:00:00Z')]
        rows += [dict(host,STATUS=1)]*3 + [dict(host,STATUS=0)]*4
        calls=[]
        def api(method,**params):
            calls.append(method)
            if method=='HostGroup.FindHosts':
                self.assertEqual(params['vecFieldsToReturn'],['KLHST_WKS_HOSTNAME'])
                self.assertTrue(params['pParams']['KLGRP_FIND_FROM_CUR_VS_ONLY'])
                if params['wstrFilter']=='(KLHST_WKS_FROM_UNASSIGNED=true)':
                    return {'PxgRetVal':17,'strAccessor':'unassigned'}
                self.assertIn('(KLHST_WKS_PRODUCT_NAME="kesl")',params['wstrFilter'])
                return {'PxgRetVal':2,'strAccessor':'kesl'}
        with patch.object(kscl,'hosts',return_value=rows):
            result=kscl.fleet(api,self.now,{})
        self.assertEqual(calls,['HostGroup.FindHosts','ChunkAccessor.Release']*2)
        self.assertEqual(result['unassigned'],17)
        self.assertEqual([result[k] for k in ('grouped','visible','managed','online','kesl')],[10,4,3,1,2])
        self.assertEqual([result[k] for k in ('visible_no_agent','visible_inactive','contacted_1d','contacted_7d')],[3,0,2,3])

    def test_connection_ip_first(self):
        for connection,expected in [(0xc0000202,'192.0.2.2'),(0,'192.0.2.1'),(None,'192.0.2.1')]:
            def lookup(method, **kwargs):
                return {'PxgRetVal':{'KLHST_WKS_CONNECT_IP_LONG':connection,'KLHST_WKS_IP_LONG':0xc0000201}}
            self.assertEqual(kscl.device_ip(lookup,'device',{}),expected)

    def test_oversized_event_window_released_before_download(self):
        calls=[]
        def api(method, **params):
            calls.append(method)
            if method.endswith('CreateEventProcessing2'):
                condition=params['pFilter']['KLEVP_RFC2254_FILTER']
                for required in ['GNRL_EA_SEVERITY=3','GNRL_EA_SEVERITY=4','GNRL_EV_VIRUS_FOUND_BY_KSN',
                                 'GNRL_EV_PLC_ATTACK_DETECTED','GNRL_EV_OBJECT_NOTCURED']:
                    self.assertIn(required,condition)
                return {'strIteratorId':'it'}
            if method.endswith('GetRecordCount'): return {'PxgRetVal':25001}
        with self.assertRaisesRegex(RuntimeError,'Event limit exceeded'):
            kscl.events(api,self.now,{})
        self.assertEqual(calls[-1],'EventProcessing.ReleaseIterator')
        self.assertNotIn('EventProcessing.GetRecordRange',calls)

    def test_outcomes_match_device_and_uid(self):
        row=dict(hostname='pc',rise_time='2026-11-30T23:59:00Z',event_db_id=928,
                 GNRL_EA_DESCRIPTION='Файл: example; Уникальный идентификатор: test-id;')
        actions=[dict(row,event_db_id=931,event_type='GNRL_EV_OBJECT_DELETED'),
                 dict(row,event_db_id=929,event_type='GNRL_EV_OBJECT_NOTCURED'),
                 dict(row,event_db_id=932,hostname='other',event_type='GNRL_EV_OBJECT_BLOCKED'),
                 dict(row,event_db_id=933,GNRL_EA_PARAM_6='different',event_type='GNRL_EV_OBJECT_CURED')]
        with patch.object(kscl,'records',return_value=actions):
            result=kscl.outcomes(lambda *a, **kw:{},self.now,{},[row])
        self.assertEqual(result,{928:'Удалён'})

    def test_attacks_day(self):
        row=dict(hostname='pc',hostdn='PC',rise_time='2026-11-30T01:00:00Z',event_db_id=12,
                 event_type='GNRL_EV_ATTACK_DETECTED',GNRL_EA_PARAM_1='Demo',GNRL_EA_PARAM_3='3405803777',
                 GNRL_EA_PARAM_2='TCP',GNRL_EA_PARAM_4='443')
        def api(method, **kwargs):
            if method=='HostGroup.GetHostInfo':return {'PxgRetVal':{'KLHST_WKS_IP_LONG':0xc0000202}}
            self.assertEqual(kscl.epoch(kwargs['pFilter']['KLEVP_EVENT_RISE_TIME_LEAST']['value']),self.now-86400)
            return {}
        with patch.object(kscl,'records',return_value=[row,dict(row,event_db_id=13)]):
            result=kscl.attacks(api,self.now,{})
            private=kscl.attacks(api,self.now,{'detection_details':False})
        self.assertEqual((result['devices'],result['count']),(1,2))
        self.assertEqual(result['rows'][0]['source'],'203.0.113.1')
        self.assertEqual(private,dict(devices=1,count=2,rows=[]))

    def test_weekly_attacks_count_distinct_devices(self):
        def api(method, **kwargs):
            bounds = kwargs['pFilter']
            self.assertEqual(kscl.epoch(bounds['KLEVP_EVENT_RISE_TIME_LEAST']['value']),self.now-7*86400)
            self.assertEqual(kscl.epoch(bounds['KLEVP_EVENT_RISE_TIME_GREATEST']['value']),self.now)
            self.assertEqual(kwargs['vecFieldsToReturn'], ['hostname','host_id'])
            return {}
        rows = [{'hostname':'a'}, {'hostname':'b'}, {'hostname':'a'}, {}]
        with patch.object(kscl,'records',return_value=rows):
            self.assertEqual(kscl.week(api,self.now,{}),dict(count=4,devices=2))

    def test_backup_error(self):
        task = dict(TASK_NAME='KLSRV_TSK_BACKUP', TASK_UNIQUE_ID='7', TASK_INFO_PARAMS={'DisplayName':'Copy'})
        replies = iter([{'strTaskIteratorId':'x'}, {'pTaskData':task}, {}, {}, {}])
        history = [dict(event_type='KLPRCI_TaskState', task_new_state=state, rise_time=date)
                   for state,date in [(4,'2026-12-01T00:00:00Z'),(3,'2026-12-02T00:00:00Z'),(32,'2026-12-03T00:00:00Z')]]
        with patch.object(kscl, 'records', return_value=(row for row in reversed(history))):
            row = kscl.jobs(lambda *a, **kw: next(replies), self.now, {})['jobs']['7']
        self.assertEqual((row['state'],row['success']), (3,self.now))
