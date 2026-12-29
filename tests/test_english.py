import json
from pathlib import Path
import re
import unittest

import yaml

from tools import english


ROOT = Path(__file__).resolve().parents[1]


class EnglishExports(unittest.TestCase):
    def translated(self, path, convert):
        raw = (ROOT / path).read_bytes()
        load = yaml.safe_load if path.endswith('.yaml') else json.loads
        source = load(raw)
        output = convert(source)
        self.assertEqual(source, load(raw))
        self.assertEqual(convert(output), output)
        self.assertNotRegex(json.dumps(output, ensure_ascii=False), '[А-Яа-яЁё]')

        def check(before, after):
            if isinstance(before, dict):
                self.assertIsNot(before, after)
                self.assertEqual(before.keys(), after.keys())
                for key in before:
                    check(before[key], after[key])
            elif isinstance(before, list):
                self.assertIsNot(before, after)
                self.assertEqual(len(before), len(after))
                for a, b in zip(before, after):
                    check(a, b)
            elif isinstance(before, str) and re.search('[А-Яа-яЁё]', before):
                macros = r'\{[^{}]+\}|\$__\w+'
                self.assertEqual(re.findall(macros, before), re.findall(macros, after))
            else:
                self.assertEqual(before, after)

        check(source, output)
        return output

    def test_zabbix(self):
        doc = self.translated('zabbix/7.0/template_kscl_hybrid.ru.yaml', english.zabbix)
        self.assertEqual(doc, yaml.safe_load((ROOT / 'zabbix/7.0/template_kscl_hybrid.yaml').read_bytes()))
        self.assertEqual(yaml.safe_load(yaml.safe_dump(doc)), doc)
        export = doc['zabbix_export']
        items = export['templates'][0]['items']
        triggers = export.get('triggers', []) + [t for i in items for t in i.get('triggers', [])]
        names = {(t['name'], t['expression']) for t in triggers}
        for trigger in triggers:
            for dep in trigger.get('dependencies', []):
                self.assertIn((dep['name'], dep['expression']), names)

    def test_dashboards(self):
        for name in ('kscl', 'details'):
            with self.subTest(name=name):
                doc = self.translated(f'grafana/postgresql/{name}.json', english.grafana)
                variable = next(v for v in doc['templating']['list'] if v['name'] == 'server')
                self.assertEqual(variable['current']['text'], 'All')
                self.assertIn("'All'", variable['query'])
                for panel in doc['panels']:
                    sql = ' '.join(t.get('rawSql', '') for t in panel.get('targets', []))
                    for override in panel.get('fieldConfig', {}).get('overrides', []):
                        matcher = override['matcher']
                        if matcher['id'] == 'byName':
                            self.assertIn('"' + matcher['options'] + '"', sql)

    def test_coverage(self):
        labels = ['Данные от серверов', 'Серверов', 'Доступно', 'Всего', 'Нет данных',
                  'Частичные данные', 'Источники', 'Серверы с данными', 'Источник данных',
                  'Данные получены', 'Избранные серверы']
        for label in labels:
            panel = english.grafana({'title': label, 'fieldName': label, 'uid': label,
                                    'rawSql': f'SELECT 1 AS "{label}"'})
            self.assertNotEqual(panel['title'], label)
            self.assertEqual(panel['uid'], label)
            self.assertEqual(panel['fieldName'], panel['title'])
            self.assertEqual(panel['rawSql'], f'SELECT 1 AS "{panel["title"]}"')
