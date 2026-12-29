import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import call, patch

import yaml
from src.kscl import install


class HybridInstall(unittest.TestCase):
    def setUp(self):
        here = Path(install.__file__).parent
        self.template = yaml.safe_load((here.parents[1] / 'zabbix/7.0/template_kscl_hybrid.yaml').read_bytes())['zabbix_export']['templates'][0]
        self.schedule = json.loads((here / 'schedule.json').read_bytes())['intervals']

    def test_active_keys_match(self):
        objects = {'services': ['postgresql@15-main'], 'ports': [5432]}
        config, params = install.agent_config(self.template, objects, 'ksc-1.example.org', 'zabbix.example.org')
        self.assertIn('Hostname=ksc-1.example.org\n', config)
        self.assertIn('TLSPSKIdentity=kscl-enrollment\n', config)
        second, _ = install.agent_config(self.template, objects, 'ksc-2.example.org', 'zabbix.example.org')
        self.assertEqual(config.replace('ksc-1.example.org', 'ksc-2.example.org'), second)
        self.assertIn('ServerActive=zabbix.example.org:10051', config)
        for item in self.template['items']:
            if item['type'] in ('SIMPLE', 'HTTP_AGENT'):
                self.assertIn('{HOST.HOST}', item.get('url', item['key']))
        keys = {line.split('=', 1)[1] for line in config.splitlines() if line.startswith('AllowKey=')}
        self.assertIn('net.tcp.port[127.0.0.1,5432]', keys)
        self.assertIn('systemd.unit.info[postgresql@15-main.service,ActiveState]', keys)
        self.assertNotIn('Server=', config)
        self.assertNotIn('Include=', config)
        self.assertIn('DenyKey=*', config)
        sections = {*self.schedule, 'pending', 'readiness', 'retries', 'discovery.ports', 'discovery.services'}
        self.assertEqual({line.split()[-1] for line in params.splitlines()}, sections)
        self.assertEqual({k for k in keys if k.startswith('kscl.')}, {'kscl.get.'+s for s in sections})

    def test_reject_invalid_extra_keys(self):
        for name, port in [('ksc\nAllowKey=*', 5432), ('test', 13000), ('test', 65536), ('test', True)]:
            with self.assertRaises(ValueError):
                install.agent_config(self.template, {'services': [name], 'ports': [port]}, 'ksc-1.example.org', 'zabbix')

    def test_factory_and_shared(self):
        factory = 'Server=127.0.0.1\nServerActive=127.0.0.1\nHostname=Zabbix server\nLogFile=/var/log/agent.log\n'
        host, server = 'kscl.example.org', 'zabbix.example.org'
        result, shared = install.configure_main(factory, host, server)
        self.assertFalse(shared)
        self.assertEqual(result, 'LogFile=/var/log/agent.log\nInclude=/etc/zabbix/kscl-monitor/agent.conf\n')
        existing = f'Hostname={host}\nServerActive={server}\nTLSConnect=psk\nTLSPSKIdentity=kscl-enrollment\nTLSPSKFile=/etc/key\n'
        result, shared = install.configure_main(existing, host, server)
        self.assertTrue(shared)
        self.assertTrue(result.startswith(existing))
        with self.assertRaises(RuntimeError):
            install.configure_main(existing.replace('kscl-enrollment', host), host, server)
        for original in (existing, 'ServerActive=other.example.org\n'):
            with self.assertRaises(RuntimeError):
                install.configure_main(original, 'other.example.org', server)

    def test_metadata_across_includes(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(install, 'MAIN', Path(tmp)/'agent.conf'), \
                patch.object(install, 'CONF', Path(tmp)/'managed'):
            folder = Path(tmp)/'conf.d'
            folder.mkdir()
            install.CONF.mkdir()
            (install.CONF/'agent.conf').write_text('HostMetadata=KSCL-LINUX\n')
            main = f'Include=conf.d/*.conf\nInclude={install.CONF}/agent.conf\n'
            self.assertEqual(install.metadata_line(main), 'HostMetadata=KSCL-LINUX\n')
            (folder/'custom.conf').write_text('Include=../metadata.conf\n')
            meta = Path(tmp)/'metadata.conf'
            meta.write_text('HostMetadata=LINUX,KSCL-LINUX\n')
            self.assertEqual(install.metadata_line(main), '')
            with self.assertRaisesRegex(RuntimeError, 'только один'):
                install.metadata_line(main+'HostMetadata=LINUX\n')
            meta.write_text('HostMetadata=LINUX\n')
            with self.assertRaisesRegex(RuntimeError, 'KSCL-LINUX'):
                install.metadata_line(main)
            meta.write_text('HostMetadataItem=system.uname\n')
            with patch('builtins.print') as warning:
                self.assertEqual(install.metadata_line(main), '')
                warning.assert_called_once()

    def test_shared_key_and_rotation(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(install, 'CONF', Path(directory)), \
                patch.object(install.sys.stdin, 'isatty', return_value=True), \
                patch.object(install.getpass, 'getpass', side_effect=['a'*64, 'b'*64]) as prompt:
            key = install.shared_psk(None, False)
            self.assertEqual(key, b'a'*64+b'\n')
            (install.CONF / 'active.psk').write_bytes(key)
            config = install.CONF / 'agent.conf'
            config.write_text('TLSPSKIdentity=kscl-enrollment\n')
            self.assertEqual(install.shared_psk(None, False), key)
            config.write_text('TLSPSKIdentity=kscl.example.org\n')
            with self.assertRaisesRegex(RuntimeError, 'change-psk'):
                install.shared_psk(None, False)
            self.assertEqual(install.shared_psk(None, True), b'b'*64+b'\n')
            self.assertEqual(prompt.call_count, 2)

    def test_psk_file_permissions_and_content(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'key'
            path.write_text('d'*64+'\n')
            path.chmod(0o644)
            with self.assertRaisesRegex(ValueError, '0600'):
                install.shared_psk(path, False)
            with patch.object(Path, 'lstat', return_value=install.os.stat_result((0o100600,0,0,1,0,0,0,0,0,0))):
                self.assertEqual(install.shared_psk(path, False), b'd'*64+b'\n')
                for invalid in ('', 'z'*64, '1'*63, 'a'*64+'\n'+'b'*64):
                    path.write_text(invalid)
                    with self.assertRaises(ValueError):
                        install.shared_psk(path, False)

    def test_missing_package(self):
        with patch.object(Path, 'is_file', return_value=False), patch.object(install.shutil, 'which', return_value=None):
            with self.assertRaisesRegex(RuntimeError, 'zabbix-agent2.*7.x.*openssl'):
                install.ensure_agent()
        with patch.object(Path, 'is_file', return_value=False), patch.object(install.shutil, 'which', return_value='apt-get'), \
                patch.object(install, 'run', side_effect=install.subprocess.CalledProcessError(100, 'apt-get')):
            with self.assertRaisesRegex(RuntimeError, 'zabbix-agent2.*7.x.*openssl'):
                install.ensure_agent()

    @patch.object(install.subprocess, 'check_output', return_value=b'zabbix_agent2 (Zabbix) 7.0.10')
    @patch.object(install.shutil, 'which', side_effect=lambda tool: tool)
    @patch.object(install, 'run')
    def test_package_and_existing_agent(self, run, which, version):
        with patch.object(Path, 'is_file', return_value=False):
            install.ensure_agent()
        self.assertEqual(run.call_args_list, [call('apt-get', 'install', '-y', 'zabbix-agent2', 'openssl')])
        run.reset_mock()
        with patch.object(Path, 'is_file', return_value=True):
            install.ensure_agent()
        run.assert_not_called()
