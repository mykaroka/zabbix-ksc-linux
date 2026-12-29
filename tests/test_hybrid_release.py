import io
import hashlib
import json
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

import yaml


class HybridRelease(unittest.TestCase):
    def test_bundle(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable, str(root/'tools/build.py'), '--output', tmp],
                           capture_output=True, check=True)
            release, = Path(tmp).glob('*.zip')
            version = (root/'VERSION').read_text().strip()
            self.assertEqual(release.name, f'zabbix-ksc-linux-{version}.zip')
            self.assertEqual((Path(tmp)/'SHA256SUMS').read_text(),
                             f'{hashlib.sha256(release.read_bytes()).hexdigest()}  {release.name}\n')
            with zipfile.ZipFile(release) as z:
                self.assertIsNone(z.testzip())
                for readme, lang in [('README.md', 'en'), ('README.ru.md', 'ru')]:
                    images = re.findall(r'!\[[^\]]*\]\((screenshots/[^)]+)\)', z.read(readme).decode())
                    self.assertEqual(len(set(images)), 4)
                    self.assertTrue(all(path.startswith(f'screenshots/{lang}/') for path in images))
                    self.assertEqual(set(images), {p for p in z.namelist() if p.startswith(f'screenshots/{lang}/')})
                self.assertEqual(sorted(n for n in z.namelist() if n.startswith('zabbix/')),
                                 ['zabbix/template_kscl_hybrid.ru.yaml', 'zabbix/template_kscl_hybrid.yaml'])
                self.assertFalse(any(name.endswith(('.psk','.pem','.zip','.db')) for name in z.namelist()))
                self.assertFalse(any(n.startswith('community/') for n in z.namelist()))
                for name in z.namelist():
                    if not name.endswith('.md'):
                        continue
                    for link in re.findall(r'\]\(([^)]+)\)', z.read(name).decode()):
                        if '://' not in link and not link.startswith('#'):
                            self.assertIn(str(Path(name).parent / link.split('#')[0]), z.namelist(), name)
                public = Path(tmp)/'community/Applications/Anti-Virus/template_kscl_hybrid/7.0'
                self.assertEqual({p.name for p in public.iterdir()}, {'README.md', 'files', 'template_kscl_hybrid.yaml'})
                for app in ('kscl/install-kscl.pyz', 'grafana/install-grafana.pyz'):
                    with tempfile.TemporaryDirectory() as isolated:
                        path = Path(isolated) / Path(app).name
                        path.write_bytes(z.read(app))
                        subprocess.run([sys.executable, '-I', path.name, '--help'], cwd=isolated,
                                       capture_output=True, check=True)
                en = z.read('zabbix/template_kscl_hybrid.yaml')
                self.assertEqual((public/'template_kscl_hybrid.yaml').read_bytes(), en)
                with zipfile.ZipFile(io.BytesIO(z.read('kscl/install-kscl.pyz'))) as agent:
                    self.assertEqual(set(agent.namelist()), {f.name for f in (public/'files').iterdir()})
                    for name in agent.namelist():
                        self.assertEqual((public/'files'/name).read_bytes(), agent.read(name))
                    checks = json.loads(agent.read('checks.json'))
                    template = yaml.safe_load(en)['zabbix_export']['templates'][0]
                    self.assertEqual(checks['template'], template['template'])
                    for group in ('items', 'discovery_rules'):
                        self.assertEqual([i['key'] for i in checks[group]],
                                         [i['key'] for i in template[group] if i['type']=='ZABBIX_ACTIVE'])
                with zipfile.ZipFile(io.BytesIO(z.read('grafana/install-grafana.pyz'))) as grafana:
                    for lang, suffix in [('en',''), ('ru','.ru')]:
                        for key, file in [('kscl', 'kscl-overview'), ('details', 'kscl-details')]:
                            self.assertEqual(grafana.read(f'{lang}/{key}.json'),z.read(f'grafana/{file}{suffix}.json'))
                        self.assertEqual(grafana.read(f'{lang}/kscl.sql'),z.read(f'grafana/kscl{suffix}.sql'))
