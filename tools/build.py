"""Build the user ZIP and a separate source tree for Zabbix Community Templates."""
import argparse
import hashlib
import io
import json
import re
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import yaml
import english


ROOT = Path(__file__).resolve().parents[1]
ZABBIX = ROOT / 'zabbix/7.0'
KSCL = ROOT / 'src/kscl'
GRAFANA = ROOT / 'grafana'


def pack(files):
    # Pin metadata so rebuilding the same inputs does not change the checksum.
    buffer = io.BytesIO()
    with ZipFile(buffer, 'w') as archive:
        for name, data in sorted(files.items()):
            info = ZipInfo(name)
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=ZIP_DEFLATED)
    return buffer.getvalue()


def grafana_files():
    sql = (GRAFANA / 'postgresql/kscl.sql').read_text(encoding='utf-8')
    files = {'kscl.sql': english.health_sql(sql), 'kscl.ru.sql': sql}
    app = {'__main__.py': (ROOT / 'src/grafana/install.py').read_bytes(),
           'en/kscl.sql': files['kscl.sql'], 'ru/kscl.sql': sql}
    for name, base in [('details', 'kscl-details'), ('kscl', 'kscl-overview')]:
        dashboard = json.loads((GRAFANA / f'postgresql/{name}.json').read_bytes())
        for obj in dashboard['panels'] + dashboard['templating']['list']:
            if obj.get('datasource', {}).get('uid') == 'kscl-pg':
                obj['datasource']['uid'] = '${DS_KSCL}'
        dashboard['__inputs'] = [dict(name='DS_KSCL', label='Zabbix PostgreSQL', type='datasource',
                                      pluginId='grafana-postgresql-datasource', pluginName='PostgreSQL')]
        for lang, suffix, data in [('ru', '.ru', dashboard), ('en', '', english.grafana(dashboard))]:
            text = json.dumps(data, ensure_ascii=False, indent=2)
            files[base+suffix+'.json'] = app[f'{lang}/{name}.json'] = text
    files['install-grafana.pyz'] = pack(app)
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'dist')
    output = parser.parse_args().output
    version = (ROOT / 'VERSION').read_text().strip()
    if not re.fullmatch(r'\d+\.\d+\.\d+', version):
        parser.error('Expected MAJOR.MINOR.PATCH in VERSION')

    en = (ZABBIX / 'template_kscl_hybrid.yaml').read_bytes()
    ru = (ZABBIX / 'template_kscl_hybrid.ru.yaml').read_bytes()
    doc = yaml.safe_load(en)
    if english.zabbix(yaml.safe_load(ru)) != doc:
        parser.error('English and Russian templates are out of sync')
    template = doc['zabbix_export']['templates'][0]
    checks = {'template': template['template']}
    for group in ('items', 'discovery_rules'):
        checks[group] = [dict(type=i['type'], key=i['key']) for i in template[group] if i['type']=='ZABBIX_ACTIVE']
    agent = {name: (KSCL / name).read_bytes() for name in
             ('kscl.py', 'create_monitor.py', 'poll.py', 'archive.py', 'cert_sync.py', 'schedule.json')}
    agent['__main__.py'] = (KSCL / 'install.py').read_bytes()
    agent['checks.json'] = json.dumps(checks, indent=2).encode()

    files = {name: (ROOT / name).read_bytes() for name in (
        'VERSION', 'LICENSE', 'README.md', 'README.ru.md', 'AUTOREGISTRATION.md', 'METRICS.md',
        'CHANGELOG.md', 'SECURITY.md', 'CONTRIBUTING.md',
        'grafana/README.md', 'grafana/README.ru.md', 'grafana/GRAFANA-INSTALL.md')}
    for lang in ('en', 'ru'):
        for image in ('grafana-overview', 'grafana-events', 'grafana-collector', 'zabbix-overview'):
            name = f'screenshots/{lang}/{image}.png'
            files[name] = (ROOT / name).read_bytes()
    files['kscl/install-kscl.pyz'] = pack(agent)
    files['kscl/CERTIFICATES.md'] = (KSCL / 'CERTIFICATES.md').read_bytes()
    files['zabbix/template_kscl_hybrid.yaml'] = en
    files['zabbix/template_kscl_hybrid.ru.yaml'] = ru
    files.update({'grafana/'+name: data for name, data in grafana_files().items()})

    folder = output / 'community/Applications/Anti-Virus/template_kscl_hybrid/7.0'
    public = {'template_kscl_hybrid.yaml': en, 'README.md': (ZABBIX / 'README.md').read_bytes()}
    public.update({'files/'+name: data for name, data in agent.items()})
    extra = [p for p in folder.rglob('*') if p.is_file() and p.relative_to(folder).as_posix() not in public]
    if extra:
        parser.error(f'Unexpected Community files; review or use a clean --output: {extra}')
    (folder / 'files').mkdir(parents=True, exist_ok=True)
    for name, data in public.items():
        (folder / name).write_bytes(data)

    release = output / f'zabbix-ksc-linux-{version}.zip'
    data = pack(files)
    release.write_bytes(data)
    (output / 'SHA256SUMS').write_text(f'{hashlib.sha256(data).hexdigest()}  {release.name}\n')
    print(release, folder, sep='\n')


if __name__ == '__main__':
    main()
