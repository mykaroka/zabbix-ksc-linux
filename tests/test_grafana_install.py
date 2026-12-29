import io
import json
import os
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest.mock import Mock, patch
from zipfile import ZipFile

from src.grafana import install as g


class GrafanaInstall(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        for name in ('datasources', 'dashboards'):
            (self.base/name).mkdir()
        self.args = Namespace(language='ru', database='zabbix', pg_socket='/run/postgresql', pg_port=5432,
                              pg_user='postgres', db_host='127.0.0.1', sslmode='disable', check=False,
                              sql_only=False, provisioning=self.base, service='grafana-server.service')
        root = Path(g.__file__).parents[2] / 'grafana/postgresql'
        self.archive = ZipFile(io.BytesIO(), 'w')
        self.addCleanup(self.archive.close)
        self.archive.writestr('ru/kscl.sql', (root / 'kscl.sql').read_bytes())
        for name in ('details.json', 'kscl.json'):
            data = json.loads((root/name).read_text().replace('kscl-pg', '${DS_KSCL}'))
            data['__inputs'] = [dict(name='DS_KSCL', pluginId=g.PLUGIN)]
            self.archive.writestr('ru/'+name, json.dumps(data))
        self.source = dict(uid='existing', name='KSCL PostgreSQL', type=g.PLUGIN, user='gf_kscl',
                           url='127.0.0.1:5432', json_data='{"database":"zabbix"}', read_only=0)
        self.data = dict(sources=[], boards=[])
        for name in ('check_service', 'inspect', 'preflight', 'psql', 'bootstrap'):
            mocked = patch.object(g, name)
            setattr(self, name, mocked.start())
            self.addCleanup(mocked.stop)
        self.inspect.return_value = self.data
        self.psql.return_value = 'f|f|t'
        stdout = patch('sys.stdout', new_callable=io.StringIO)
        self.stdout = stdout.start()
        self.addCleanup(stdout.stop)

    def install(self):
        g.install(self.args, self.archive)

    def test_clean_install(self):
        self.install()
        _, boards, secret = self.bootstrap.call_args.args
        self.assertEqual(set(boards), {'kscl-fleet','kscl-details'})
        self.assertNotIn('DS_KSCL', str(boards))
        self.assertNotIn(secret, self.stdout.getvalue())
        sql = self.psql.call_args_list[1].args[1]
        self.assertNotIn(secret, sql)
        self.assertIn('SCRAM-SHA-256$', sql)
        self.assertEqual(sql.count('COMMIT;'), 1)
        self.assertEqual(self.psql.call_args.args[-1], secret)

    def test_existing_user_edits_survive(self):
        self.data.update(sources=[self.source], boards=[dict(uid=k, title='Edited '+k, provider=None)
                         for k in ('kscl-fleet', 'kscl-details')])
        self.psql.return_value = 't|t|t'
        self.install()
        self.bootstrap.assert_not_called()
        self.preflight.assert_not_called()
        self.assertNotIn('ALTER ROLE', str(self.psql.call_args_list))
        self.data['boards'].pop()
        self.install()
        _, pending, secret = self.bootstrap.call_args.args
        self.assertEqual(list(pending), ['kscl-details'])
        self.assertIsNone(secret)
        self.assertEqual(pending['kscl-details']['panels'][0]['datasource']['uid'], 'existing')

    def test_conflicts_and_partial_state(self):
        for state in ('f|t|t', 't|f|t', 'f|f|f', 't|t|t'):
            self.psql.return_value = state
            with self.assertRaises(RuntimeError):
                self.install()
        self.data['sources'] = [dict(self.source, user='postgres')]
        with self.assertRaises(RuntimeError):
            self.install()
        self.data['sources'] = [self.source]
        self.data['boards'] = [dict(uid='kscl-fleet', title='Managed elsewhere', provider='custom')]
        with self.assertRaises(RuntimeError):
            self.install()
        self.bootstrap.assert_not_called()

    def test_check_and_sql_only(self):
        self.args.check = True
        self.install()
        self.assertTrue(self.psql.call_args.args[1].startswith('BEGIN READ ONLY'))
        self.args.sql_only = True
        self.args.check = False
        self.inspect.reset_mock()
        self.check_service.reset_mock()
        with patch.object(g.sys.stdin, 'isatty', return_value=True), patch.object(g.getpass, 'getpass', return_value='x'*20):
            self.install()
        self.inspect.assert_not_called()
        self.check_service.assert_not_called()
        self.bootstrap.assert_not_called()

    def test_tcp_failure_prevents_restart(self):
        self.psql.side_effect = ['f|f|t', '', RuntimeError('denied')]
        with self.assertRaises(RuntimeError):
            self.install()
        self.bootstrap.assert_not_called()


class LocalProcesses(unittest.TestCase):
    @patch.object(g.subprocess, 'run', return_value=Mock(returncode=0, stdout=b't'))
    def test_psql_drops_privileges(self, run):
        args = Namespace(pg_socket='/run/postgresql', pg_user='postgres', database='zabbix', pg_port=5432)
        g.psql(args, 'select true')
        self.assertEqual(run.call_args.kwargs['user'], 'postgres')
        self.assertEqual(run.call_args.kwargs['cwd'], '/')
        self.assertEqual(run.call_args.kwargs['extra_groups'], [])

    def test_files_removed_only_after_import_and_detach(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ('dashboards', 'datasources'):
                (root/folder).mkdir()
            args = Namespace(provisioning=root, database='zabbix', db_host='localhost', pg_port=5432, sslmode='disable')
            def wait(args, keys, provider):
                cfg = json.loads((root/'dashboards/kscl-once.yaml').read_text())['providers'][0]
                self.assertTrue(cfg['disableDeletion'])
                self.assertEqual((root/'kscl-once/kscl-fleet.json').exists(), provider is not None)
                self.assertEqual((root/'datasources/kscl-once.yaml').stat().st_mode & 0o777, 0o640)
                return {'sources':[{'read_only':0}]}
            with patch.object(g, 'systemctl') as service, patch.object(g, 'wait_for', side_effect=wait), \
                    patch.object(g.grp,'getgrnam',return_value=Mock(gr_gid=os.getgid())), \
                    patch.object(g.os,'chown'), patch.object(g.os,'fchown'):
                g.bootstrap(args, {'kscl-fleet': {}}, 'temporary')
                service.assert_called_once_with(args, 'restart')
                self.assertFalse(any(f.is_file() for f in root.rglob('*')))
                service.side_effect = RuntimeError('failed')
                with self.assertRaises(RuntimeError):
                    g.bootstrap(args, {'kscl-fleet': {}}, 'temporary')
                self.assertFalse(any(f.is_file() for f in root.rglob('*')))
