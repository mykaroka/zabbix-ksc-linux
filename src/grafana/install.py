"""One-time local dashboard import for Grafana 11 and Zabbix PostgreSQL."""
import argparse
import base64
import fcntl
import getpass
import grp
import hashlib
import hmac
import json
import os
import re
import secrets
import stat
import subprocess
import sys
import time
from pathlib import Path
from zipfile import BadZipFile, ZipFile


PLUGIN = 'grafana-postgresql-datasource'
NAME = 'KSCL PostgreSQL'
UID = 'kscl-pg'
PROVIDER = 'kscl-once'
ENV = {'PATH': '/usr/sbin:/usr/bin:/sbin:/bin', 'LANG': 'C.UTF-8'}


def psql(args, sql, password=None):
    env = dict(ENV, PGCLIENTENCODING='UTF8', PGCONNECT_TIMEOUT='5')
    host, user = args.pg_socket, args.pg_user
    if password is not None:
        host, user = args.db_host, 'gf_kscl'
        env.update(PGPASSWORD=password, PGSSLMODE=args.sslmode)
    cmd = ['psql', '-XwqAt', '-v', 'ON_ERROR_STOP=1', '-h', host, '-p', str(args.pg_port),
           '-U', user, '-d', args.database]
    result = subprocess.run(cmd, input=sql.encode(), capture_output=True, timeout=60,
                            env=env, cwd='/', user='postgres', group='postgres', extra_groups=[])
    if result.returncode:
        if password is not None:
            raise RuntimeError('Нет доступа для gf_kscl. Проверьте pg_hba.conf, SCRAM, TLS и мандатные атрибуты Astra. См. инструкцию по восстановлению.')
        raise RuntimeError('Ошибка psql. Проверьте базу Zabbix, локальный доступ и права администратора.')
    return result.stdout.decode().strip()


def verifier(password):
    # Only the SCRAM verifier may appear in PostgreSQL statement logs.
    salt = secrets.token_bytes(16)
    key = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 4096)
    stored = hashlib.sha256(hmac.digest(key, b'Client Key', 'sha256')).digest()
    server = hmac.digest(key, b'Server Key', 'sha256')
    s, c, v = (base64.b64encode(x).decode() for x in (salt, stored, server))
    return f'SCRAM-SHA-256$4096:{s}${c}:{v}'


def systemctl(args, command):
    result = subprocess.run(['systemctl', command, args.service], cwd='/', env=ENV,
                            capture_output=True, timeout=120)
    if result.returncode:
        raise RuntimeError(f'Ошибка systemctl {command} {args.service}. Проверьте журнал службы.')


# Read metadata only, as the service user. Grafana alone writes its own DB.
INSPECT = '''
import json, sqlite3, sys
from pathlib import Path
db = sqlite3.connect(Path(sys.argv[1]).as_uri()+'?mode=ro', uri=True, timeout=3)
db.execute('PRAGMA query_only=ON')
db.execute('PRAGMA trusted_schema=OFF')
db.row_factory = sqlite3.Row
def rows(sql): return [dict(r) for r in db.execute(sql)]
print(json.dumps({
    'sources': rows("""SELECT uid, name, type, user, url, json_data, read_only FROM data_source
                       WHERE org_id=1 AND (uid='kscl-pg' OR name='KSCL PostgreSQL' OR user='gf_kscl')"""),
    'boards': rows("""SELECT d.uid, d.title, p.name AS provider FROM dashboard d
                      LEFT JOIN dashboard_provisioning p ON p.dashboard_id=d.id WHERE d.org_id=1"""),
    'org': bool(db.execute('SELECT 1 FROM org WHERE id=1').fetchone())
}))
'''


def inspect(args):
    result = subprocess.run(['/usr/bin/python3', '-IB', '-c', INSPECT, str(args.grafana_db)],
                            cwd='/', env=ENV, user='grafana', group='grafana', extra_groups=[],
                            capture_output=True, timeout=12)
    if result.returncode:
        raise RuntimeError('Не удалось прочитать метаданные SQLite Grafana 11. Проверьте --grafana-db или используйте --sql-only.')
    data = json.loads(result.stdout)
    if not data['org']:
        raise RuntimeError('В Grafana нет организации 1.')
    return data


def check_service(args):
    systemctl(args, 'is-active')
    pid = subprocess.check_output(['systemctl', 'show', args.service, '--property=MainPID', '--value'],
                                  cwd='/', env=ENV, timeout=10, text=True).strip()
    proc = Path('/proc') / str(int(pid))
    if not any(fd.resolve() == args.grafana_db for fd in (proc/'fd').iterdir()):
        raise RuntimeError('Служба не использует указанную SQLite Grafana. Проверьте --grafana-db.')
    binary = (proc/'exe').resolve()
    version = subprocess.check_output([binary, '--version'], cwd='/', env=ENV, user='grafana',
                                      group='grafana', extra_groups=[], timeout=10, text=True)
    if not re.search(r'\bversion 11\.', version, re.I):
        raise RuntimeError('Требуется Grafana 11. Для других версий используйте --sql-only.')


def plan(args, archive, data):
    sources = data['sources']
    uid = UID
    if sources:
        ds = sources[0]
        cfg = json.loads(ds['json_data'] or '{}')
        if (len(sources) != 1 or ds['type'] not in ('postgres', PLUGIN) or ds['user'] != 'gf_kscl'
                or ds['url'] != f'{args.db_host}:{args.pg_port}' or cfg.get('database') != args.database
                or not re.fullmatch('[A-Za-z0-9_-]{1,40}', ds['uid'])
                or args.sslmode == 'verify-full' and cfg.get('sslmode') != 'verify-full'):
            raise RuntimeError('Конфликт источника Grafana. Проверьте адрес, базу и пользователя.')
        uid = ds['uid']
    existing = {b['uid']: b for b in data['boards']}
    pending = {}
    for file, key in [('details.json', 'kscl-details'), ('kscl.json', 'kscl-fleet')]:
        board = json.loads(archive.read(args.language+'/'+file).decode().replace('${DS_KSCL}', uid))
        if board['uid'] != key or [i['name'] for i in board.pop('__inputs')] != ['DS_KSCL']:
            raise RuntimeError('Неверный формат панели в архиве.')
        if key in existing:
            if not sources or existing[key]['provider'] is not None:
                raise RuntimeError('Конфликт управляемой панели: '+key)
            print('Сохранена существующая панель:', key)
        elif any(b['title'] == board['title'] for b in data['boards']):
            raise RuntimeError('Заголовок панели уже занят: '+key)
        else:
            pending[key] = board
    return pending


def preflight(args):
    staging = args.provisioning / PROVIDER
    if os.path.lexists(staging):
        info = staging.lstat()
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid or info.st_mode & 0o022
                or info.st_gid != grp.getgrnam('grafana').gr_gid or any(staging.iterdir())):
            raise RuntimeError('Проверьте каталог разового импорта: '+str(staging))
    for folder in (args.provisioning/'datasources', args.provisioning/'dashboards'):
        for path in (*reversed(folder.parents), folder):
            info = path.lstat()
            if not stat.S_ISDIR(info.st_mode) or info.st_uid or info.st_mode & 0o022:
                raise RuntimeError(f'Небезопасный каталог: {path}')
        for file in folder.iterdir():
            if file.suffix not in ('.yaml','.yml'):
                continue
            if (not stat.S_ISREG(file.lstat().st_mode) or file.name == PROVIDER+'.yaml' or
                    any(s in file.read_bytes() for s in (b'kscl-pg', b'KSCL PostgreSQL', b'kscl-once'))):
                raise RuntimeError(f'Конфликт provisioning: {file}')


def wait_for(args, keys, provider):
    for _ in range(30):
        time.sleep(1)
        data = inspect(args)
        actual = {b['uid']: b['provider'] for b in data['boards']}
        if data['sources'] and all(k in actual and actual[k] == provider for k in keys):
            return data
    raise RuntimeError('Не подтверждён импорт или отвязка панелей. Проверьте журнал Grafana до повтора.')


def bootstrap(args, pending, password):
    gid = grp.getgrnam('grafana').gr_gid
    folder = args.provisioning / PROVIDER
    if not folder.exists():
        folder.mkdir(mode=0o750)
        os.chown(folder, 0, gid)
        folder.chmod(0o750)
    created = []

    def put(path, obj):
        # JSON is a YAML subset. Never replace a pre-existing configuration file.
        with path.open('x', encoding='utf-8') as f:
            created.append(path)
            json.dump(obj, f, ensure_ascii=False)
            f.flush()
            os.fchown(f.fileno(), 0, gid)
            os.fchmod(f.fileno(), 0o640)

    try:
        if password:
            source = dict(name=NAME, uid=UID, orgId=1, type=PLUGIN, access='proxy', editable=True,
                          url=f'{args.db_host}:{args.pg_port}', user='gf_kscl', secureJsonData={'password':password},
                          jsonData=dict(database=args.database, sslmode=args.sslmode, maxOpenConns=3, maxIdleConns=2))
            put(args.provisioning/'datasources'/(PROVIDER+'.yaml'), dict(apiVersion=1, datasources=[source]))
        for key, board in pending.items():
            put(folder/(key+'.json'), board)
        provider = dict(name=PROVIDER, orgId=1, type='file', disableDeletion=True, allowUiUpdates=True,
                        updateIntervalSeconds=2, options={'path':str(folder)})
        put(args.provisioning/'dashboards'/(PROVIDER+'.yaml'), dict(apiVersion=1, providers=[provider]))
        print('Перезапуск Grafana для разового импорта...')
        systemctl(args, 'restart')
        wait_for(args, pending, PROVIDER)
        # With disableDeletion Grafana unprovisions missing files while the reader
        # is still running. Removing the provider first can delete dashboards.
        for key in pending:
            (folder/(key+'.json')).unlink()
        data = wait_for(args, pending, None)
        if password and data['sources'][0]['read_only']:
            raise RuntimeError('Проверьте доступность редактирования источника Grafana.')
    finally:
        for path in reversed(created):
            path.unlink(missing_ok=True)


def install(args, archive):
    sql = archive.read(args.language+'/kscl.sql').decode().rstrip()
    if not sql.endswith('\nCOMMIT;'):
        raise RuntimeError('Неожиданный формат kscl.sql.')
    if not args.sql_only:
        check_service(args)
        data = inspect(args)
        pending = plan(args, archive, data)
        if pending:
            preflight(args)
    state = psql(args, """BEGIN READ ONLY;
        SELECT EXISTS(SELECT FROM pg_roles WHERE rolname='gf_kscl'),
               to_regnamespace('gf_kscl_data') IS NOT NULL,
               to_regclass('public.hosts') IS NOT NULL AND to_regclass('public.items') IS NOT NULL
               AND to_regclass('public.history_uint') IS NOT NULL;
        COMMIT;""")
    exists = state == 't|t|t'
    if state not in ('t|t|t', 'f|f|t') or (not args.sql_only and exists != bool(data['sources'])):
        raise RuntimeError('Проверьте таблицы Zabbix, роль gf_kscl, схему и источник. Автовосстановления нет.')
    password = None
    if exists:
        psql(args, 'BEGIN READ ONLY; SET LOCAL ROLE gf_kscl; SELECT * FROM gf_kscl_data.servers LIMIT 1; '
             'SELECT * FROM gf_kscl_data.health(0) LIMIT 0; COMMIT;')
    else:
        print('Требуется создать роль gf_kscl и схему gf_kscl_data.')
        if not args.check:
            if args.sql_only:
                if not sys.stdin.isatty():
                    raise RuntimeError('Для ручной установки нужен терминал.')
                password = getpass.getpass('Новый пароль PostgreSQL для gf_kscl: ')
                if not re.fullmatch('[!-~]{16,128}', password) or password != getpass.getpass('Повторите пароль: '):
                    raise RuntimeError('Пароли не совпадают или не содержат 16–128 печатных ASCII-символов без пробелов.')
            else:
                password = secrets.token_urlsafe(32)
            psql(args, sql[:-7] + f"ALTER ROLE gf_kscl PASSWORD '{verifier(password)}';\nCOMMIT;\n")
            print('Роль и схема созданы. При сбое источника потребуется ручная проверка.')
            psql(args, 'SELECT * FROM gf_kscl_data.servers LIMIT 1;', password)
    if not args.sql_only and pending:
        print('Панели для импорта:', ', '.join(pending))
        if not args.check:
            bootstrap(args, pending, password)
            print('Панели отвязаны от файлов. Изменения сохраняются в Grafana.')
    print('Проверка завершена без изменений.' if args.check else 'Установка завершена.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--language', choices=('ru','en'), default='ru',
                        help='Language of new dashboards and SQL diagnostics, independent of Zabbix (default: ru)')
    parser.add_argument('--sql-only', action='store_true', help='Prepare PostgreSQL only; do not access or restart Grafana')
    parser.add_argument('--grafana-db', type=Path, default=Path('/var/lib/grafana/grafana.db'))
    parser.add_argument('--provisioning', type=Path, default=Path('/etc/grafana/provisioning'))
    parser.add_argument('--service', default='grafana-server.service')
    parser.add_argument('--database', default='zabbix')
    parser.add_argument('--pg-socket', default='/var/run/postgresql')
    parser.add_argument('--pg-port', type=int, default=5432)
    parser.add_argument('--pg-user', default='postgres')
    parser.add_argument('--db-host', choices=('127.0.0.1','localhost'), default='127.0.0.1')
    parser.add_argument('--sslmode', choices=('disable', 'verify-full'), default='disable')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if (not re.fullmatch(r'[A-Za-z0-9_-]+', args.database) or not 1 <= args.pg_port <= 65535
            or not args.pg_socket.startswith('/') or ',' in args.pg_socket):
        parser.error('Проверьте имя БД, порт и каталог сокета.')
    if os.geteuid() != 0:
        parser.error('Запустите от root: sudo python3 -I install-grafana.pyz')
    if (not re.fullmatch(r'grafana[\w.-]*\.service', args.service) or not args.grafana_db.is_absolute()
            or not args.provisioning.is_absolute() or '..' in args.provisioning.parts):
        parser.error('Проверьте имя службы и абсолютные пути Grafana.')
    os.umask(0o077)
    with ZipFile(sys.argv[0]) as archive:
        if args.check:
            return install(args, archive)
        with open('/run/kscl-grafana.lock', 'a', opener=lambda p, flags: os.open(p, flags | os.O_NOFOLLOW, 0o600)) as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise RuntimeError('Уже запущена другая установка KSCL для Grafana.') from None
            install(args, archive)


if __name__ == '__main__':
    try:
        main()
    except RuntimeError as error:
        sys.exit(str(error))
    except (OSError, EOFError, ValueError, KeyError, TypeError, AttributeError, BadZipFile, subprocess.SubprocessError):
        sys.exit('Ошибка запуска. Проверьте архив, права, пути Grafana, psql и systemd.')
