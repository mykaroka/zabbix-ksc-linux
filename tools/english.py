"""Build English presentation text without changing monitoring or dashboard IDs."""
from copy import deepcopy
import json
from pathlib import Path
import re

ZABBIX = {
    'доступность': 'Availability', 'версия': 'Version',
    'Нет данных Agent 2 или связи с Zabbix': 'No Agent 2 data or no connection to Zabbix',
    'Нет связи с хостом со стороны Zabbix': 'Host unreachable from Zabbix',
    'ICMP с сервера Zabbix': 'ICMP from the Zabbix server',
    'Получение данных': 'Get data', 'Сервер': 'Server', 'Устройства': 'Fleet',
    'Задачи': 'Tasks', 'Лицензии': 'Licenses', 'События': 'Events',
    'Сетевые атаки за 24 часа': 'Network attacks in 24 hours',
    'Сетевые атаки за 7 дней': 'Network attacks in 7 days',
    'Детали обнаружений': 'Detection details', 'Статистика угроз': 'Threat statistics',
    'Подключения пользователей к KSCL': 'KSCL user connections',
    'Веб-консоль и TLS': 'Web Console and TLS', 'Разделы в ожидании': 'Pending sections',
    'Готовность локального API': 'Local API readiness', 'Повторы после отказа': 'Retries after failure',
    'форма входа': 'Login form',
    'Перенаправление HTTPS': 'HTTPS redirect', 'Плагины Web Console': 'Web Console plugins',
    'Управление Web Console': 'Web Console management', 'Очередь Web Console': 'Web Console queue',
    'Веб-сервер KSCL': 'KSCL web server', 'Локальный порт агентов': 'Local Network Agent port',
    'Сервер администрирования': 'Administration Server', 'Мобильные устройства': 'Mobile devices',
    'Прокси активации': 'Activation proxy', 'Внешний TCP': 'External TCP',
    'Состояние службы kladminserver_srv': 'kladminserver_srv service status',
    'Агент администрирования': 'Network Agent', 'Служба Web Console': 'Web Console service',
    'Внешний доступ': 'External access', 'нет ответа приложения': 'Application not responding',
    'не открывается страница входа': 'Login page unavailable',
    'Локальный API не готов более 3 минут': 'Local API not ready for more than 3 minutes',
    'Для восстановления требуется ответ приложения и доступность основных портов, не только состояние systemd.':
        'Recovery requires an application response and reachable core ports, not just an active systemd service.',
    'Обнаружение задач': 'Discover tasks', 'Обнаружение лицензий': 'Discover licenses',
    'Обнаружение устройств': 'Discover devices', 'Задача {#NAME}': 'Task {#NAME}',
    'Лицензия {#NAME}': 'License {#NAME}', 'Устройство {#NAME}': 'Device {#NAME}',
    'результат': 'Result', 'последний успех': 'Last success', 'контроль истечения': 'Expiration monitoring',
    'дата окончания': 'Expiration date', 'тип': 'Type', 'используется сервером': 'Used by server',
    'активных назначений': 'Active assignments', 'дата выпуска баз': 'Database release date',
    'последний контакт': 'Last contact', 'на связи': 'Online', 'защита': 'Protection',
    'необработанные объекты': 'Unresolved objects', 'состояние сервера и защиты': 'Server and protection status',
    'Гибридный контроль': 'Hybrid monitoring', 'Связь с Agent 2': 'Agent 2 connectivity',
    'Порты KSCL': 'KSCL ports', 'Службы KSCL': 'KSCL services', 'Опрос сервера': 'Server poll',
    'Защита': 'Protection', 'Инвентарь и связь': 'Inventory and connectivity', 'Угрозы': 'Threats',
    'Сетевые атаки': 'Network attacks', '24 часа': '24 hours', '7 дней': '7 days',
    'Атаки': 'Attacks', 'Атакованные устройства': 'Attacked devices', 'Успешный опрос': 'Successful poll',
    'Периоды и TLS': 'Time windows and TLS', 'Лицензии и задачи': 'Licenses and tasks',
    'Опрос задач': 'Task poll', 'Опрос лицензий': 'License poll',
}


def _name(text, captions):
    # Trigger dependencies must receive exactly the same names as their triggers.
    parts = re.split(r'(: | · )', text)
    for i, part in enumerate(parts):
        if part in captions:
            parts[i] = captions[part]
        elif match := re.fullmatch(r'служба (\S+) не активна', part):
            parts[i] = f'Service {match[1]} is inactive'
        elif match := re.fullmatch(r'(локальный )?(TCP \d+) недоступен( при открытом локальном порте)?', part):
            parts[i] = ('Local ' if match[1] else '') + match[2] + ' unavailable'
            if match[3]:
                parts[i] += ' despite an open local port'
    return ''.join(parts)


def zabbix(doc):
    """Derive short widget captions from the same translated item names."""
    names = json.loads(Path(__file__).with_name('item_names.json').read_bytes())
    result = deepcopy(doc)
    captions = ZABBIX.copy()
    for template in result['zabbix_export'].get('templates', []):
        for item in template.get('items', []):
            if item['key'] in names and re.search('[А-Яа-яЁё]', item['name']):
                name = names[item['key']]
                captions.setdefault(item['name'].split(': ')[-1], name.split(': ')[-1])
                item['name'] = name

    def translate(obj):
        for key in ('name', 'description', 'event_name'):
            if isinstance(obj.get(key), str):
                obj[key] = _name(obj[key], captions)

    _visit(result, translate)
    return result


def _visit(value, translate):
    if isinstance(value, dict):
        translate(value)
        for child in value.values():
            _visit(child, translate)
    elif isinstance(value, list):
        for child in value:
            _visit(child, translate)


GRAFANA = {
    'Источники 24 ч': 'Sources 24h', 'Источники 7 д': 'Sources 7d',
    'KSCL · Обзор инфраструктуры': 'KSCL · Infrastructure overview',
    'Обзор инфраструктуры': 'Infrastructure overview', 'Серверы KSCL': 'KSCL servers',
    'Состояние парка': 'Fleet status', 'Обнаружения угроз': 'Threat detections',
    'Необработанные угрозы': 'Unresolved threats',
    'Сетевые атаки · события и уникальные цели': 'Network attacks · Events and distinct targets',
    'Обнаруженные угрозы и результат · 24 часа': 'Detected threats and outcomes · 24 hours',
    'Активные проблемы и сбои опроса': 'Active problems and polling failures',
    'Подключение пользователя к KSCL': 'User connections to KSCL',
    'Детали и самоконтроль': 'Details and collector health',
    'KSCL · Детали и самоконтроль': 'KSCL · Details and collector health',
    'Самоконтроль сборщиков · последний опрос': 'Collector health · Latest poll',
    'Диагностика серверов · Open API, веб-консоль и сроки TLS': 'Server diagnostics · Open API, Web Console and TLS expiry',
    'Связь агентов и защита · количество устройств': 'Agent connectivity and protection · Device counts',
    'Распределение устройств по операционным системам': 'Devices by operating system',
    'Сетевые атаки · 24 часа': 'Network attacks · 24 hours', 'Сетевые атаки · 7 дней': 'Network attacks · 7 days',
    'Проблемы Zabbix и диагностика опроса': 'Zabbix problems and polling diagnostics',
    'Устройства · динамика парка': 'Devices · Fleet trends',
    'Обнаружения за 10 минут и невылеченные объекты': 'Detections per 10 minutes and unresolved objects',
    'Связь с сервером · 1 в норме, 0 сбой': 'Server connectivity · 1 healthy, 0 failed',
    'Очередь синхронизации': 'Sync queue length',
    'Последняя запись Zabbix · на конец периода': 'Latest Zabbix record · End of time range',
    'Данные от серверов': 'Data from servers', 'Серверов': 'Servers', 'Доступно': 'Available',
    'Всего': 'Total', 'Нет данных': 'No data', 'Частичные данные': 'Partial data',
    'Источники': 'Sources', 'Серверы с данными': 'Servers with data', 'Источник данных': 'Data source',
    'Данные получены': 'Data received', 'Избранные серверы': 'Selected servers',
    'Все': 'All', 'Ошибка опроса Open API': 'Open API poll failed', 'В норме': 'Healthy',
    'Нет свежих данных API': 'No recent API data', 'Веб-консоль недоступна': 'Web Console unavailable',
    'Открыта проблема Zabbix': 'Open Zabbix problem', 'Сервер': 'Server', 'Статус': 'Status',
    'IP соединения / IP': 'Connection IP / IP', 'IP цели': 'Target IP', 'Open API до': 'Open API expiry',
    'Аврора': 'Aurora OS', 'Агенты на связи': 'Online agents', 'Активна: ': 'Active: ',
    'Атак · 24 ч': 'Attacks · 24 h', 'Атак · 7 дней': 'Attacks · 7 days', 'Байт': 'Bytes',
    'В группах': 'In groups', 'Важность': 'Severity', 'Веб-консоль': 'Web Console',
    'Веб-консоль до': 'Web Console expiry', 'Вердикт': 'Verdict', 'Видимы KSCL': 'Visible to KSCL',
    'Видны без агента': 'Visible without agent', 'Видны, агент неактивен': 'Visible with inactive agent',
    'Всего агентов KSC': 'Total KSC agents', 'Всего с KESL': 'Total with KESL',
    'Всего с агентом KSC': 'Total with KSC agent', 'Высокая': 'High', 'Детект': 'Detection',
    'Диагностика': 'Diagnostics', 'Доля': 'Share', 'Другие ОС': 'Other operating systems',
    'За 24 часа': 'Last 24 hours', 'За 30 дней': 'Last 30 days', 'За 7 дней': 'Last 7 days',
    'Записи': 'Records', 'Запросы': 'Requests', 'Информация': 'Information', 'Источник': 'Source',
    'Когда': 'Time', 'Начало': 'Start', 'Не вылечено': 'Unresolved', 'Не задана': 'Not classified',
    'Не определена': 'Unknown', 'Не указан': 'Not specified', 'Нераспределённые': 'Unassigned',
    'Нет подтверждения': 'Unconfirmed', 'Обнаружения (окно 10 мин)': 'Detections (10 min window)',
    'Обнаружения · 10 мин': 'Detections · 10 min', '^Обнаружения': '^Detections', 'Объекты': 'Objects',
    'Окончание': 'End', 'Операционная система': 'Operating system', 'Опрос': 'Poll', 'Парк': 'Fleet',
    'Полнота': 'Completeness', 'Пользователь': 'User', 'Порт цели': 'Target port',
    'Предупреждение': 'Warning', 'Проблема': 'Problem', 'Проверить': 'Check', 'Протокол': 'Protocol',
    'Раздел': 'Section', 'Результат': 'Outcome', 'С агентом': 'With agent', 'Связь': 'Connectivity',
    'Связь за 24 ч': 'Contact in 24 h', 'Связь за 24 часа': 'Contact in 24 hours',
    'Связь за 7 дней': 'Contact in 7 days', '^Связь за.*$': '^Contact in.*$',
    'Сервер KSCL': 'KSCL server', 'Средняя': 'Average', 'Старые базы': 'Outdated databases',
    'Тип': 'Type', 'Успех': 'Last success', 'Устройств': 'Devices', 'Файл / объект': 'File / object',
    'Хост': 'Host', 'Целей · 24 ч': 'Targets · 24 h', 'Целей · 7 дней': 'Targets · 7 days',
    'Цель': 'Target', 'Чрезвычайная': 'Disaster', 'мс': 'ms',
    'Статус на конец периода. Красный: недоступность сервиса, устаревший опрос или активная проблема Zabbix. См. таблицу активных проблем.':
        'Status at the end of the time range. Red indicates an unavailable service, stale poll or active Zabbix problem. See the active problems table.',
    'Все типы Network Agent в группах, включая отключённые. Связь за период — число устройств по последнему контакту, не сеансы. Видимость — отдельный флаг KSCL.':
        'Includes all Network Agent types in groups, even offline devices. Contact counts devices by last contact, not sessions. Visibility is a separate KSCL flag.',
    'Последние 24 часа, 7 и 30 суток от времени опроса. Периоды не складываются.':
        'The last 24 hours, 7 days and 30 days as of the poll. Do not add these overlapping counts.',
    'Последнее известное число необработанных объектов, включая отключённые устройства.':
        'Last known number of unresolved objects, including offline devices.',
    'Скользящие 24 и 168 часов. Одно устройство учитывается один раз на сервер за весь период, независимо от количества атак. Суточный опрос каждые 5 минут, недельный каждый час.':
        'Rolling 24-hour and 168-hour windows. Each device counts once per server per window regardless of attack count. Daily totals refresh every 5 minutes, weekly totals hourly.',
    'До 200 строк за 24 часа на конец периода. Приоритет IP соединения, затем IP карточки. Последний подтверждённый результат по идентификатору объекта и хоста.':
        'Up to 200 rows for the final 24 hours of the range. The connection IP takes precedence over the device record IP. Shows the latest confirmed outcome by object and host ID.',
    'На конец периода. При отсутствии проблем таблица пуста. История доступна в разделе деталей.':
        'As of the end of the time range. The table is empty if there are no problems. See Details for history.',
    'Последние 200 событий KLAUD_EV_SERVERCONNECT за выбранное время. Это подключения, в том числе API, а не обязательно ручные входы. Исключения заданы на сборщике.':
        'Latest 200 KLAUD_EV_SERVERCONNECT events in the selected range. These include API connections, not just interactive logins. Exclusions are configured on the collector.',
    'Длительность и объём тела ответов, не весь сетевой трафик. Проверить: ошибка или ограниченный список. Опоздания и пропуск полного запуска контролирует nodata в Zabbix.':
        'Duration and response body size, not total traffic. Check indicates an error or truncated list. Zabbix nodata monitors late or missed full runs.',
    'Причина цвета плитки на конец периода. Ошибка опроса не доказывает остановку сервиса: проверьте доступ, TLS и журнал сборщика.':
        'Explains the tile color at the end of the range. A failed poll does not prove a service outage. Check access, TLS and the collector log.',
    'Нераспределённые устройства показаны отдельно и не входят в остальные показатели парка. Видимость по флагу KSCL не означает свежего контакта. На связи — видимые устройства с активным агентом и свежим контактом.':
        'Unassigned devices are separate from other fleet metrics. KSCL visibility does not imply recent contact. Online devices are visible with an active agent and recent contact.',
    'За 24 часа и 7 дней — количество устройств из текущих групп с последним контактом агента в этом окне. Не число сеансов. Видимые без агента и видимые с неактивным агентом подсчитаны по отдельным устройствам. Неактивен также агент без свежего контакта.':
        'The 24-hour and 7-day counts cover devices in current groups whose last agent contact falls within the window, not sessions. Counts of visible devices without an agent or with an inactive agent are distinct device counts. Inactive includes agents without recent contact.',
    'Устройства в группах выбранных серверов, включая отключённые. Нераспределённые не входят. Доля от всех записей в группах, включая неизвестную ОС. Неполные и устаревшие снимки исключаются по каждому серверу отдельно.':
        'Grouped devices including offline devices and unknown operating systems, excluding unassigned devices. Incomplete or stale snapshots are excluded per server.',
    'Адрес источника и сигнатура получены из события. Вердикт не подтверждает блокировку. IP цели берётся из карточки KSCL.':
        'The event supplies the source address and signature. The verdict does not confirm blocking. The target IP comes from the KSCL device record.',
    'Последние 200 записей за 168 часов из сохранённых снимков Zabbix. Недельный счётчик запрашивает журнал KSCL независимо от глубины детальной истории.':
        'Latest 200 records over 168 hours from stored Zabbix snapshots. The weekly count queries the KSCL log independently of detailed history retention.',
    'Активна — на конец выбранного периода условие триггера ещё не снято. Окончание — когда Zabbix закрыл проблему, а не подтверждение лечения угрозы. Диагностика — текущий сбой опроса без отдельного события Zabbix.':
        'Active means the trigger was still firing at the end of the range. End is when Zabbix closed the problem, not confirmation of remediation. Diagnostics indicates a current polling failure without a separate Zabbix event.',
    'Каждая точка обнаружений относится к предыдущим 10 минутам. Окна пересекаются, их нельзя складывать. Неизменные значения сохраняются раз в час.':
        'Each detection point covers the preceding 10 minutes. Do not sum overlapping windows. Unchanged values are stored hourly.',
}


# Match complete quoted tokens only, including PostgreSQL doubled quote escapes.
_QUOTED = re.compile(r'''"(?:[^"]|"")*"|'(?:[^']|'')*' ''', re.VERBOSE)


def health_sql(sql):
    for src, dst in {
        'Опрос успешен':'Poll succeeded', 'Ошибка опроса':'Poll failed', 'Нет данных':'No data',
        'Не проверяется':'Not checked', 'Доступна':'Available', 'Недоступна':'Unavailable',
        'Нет свежего ответа сборщика Open API':'No recent Open API response',
        'Не получена статистика через Open API. Проверьте kscl.server.error':'No Open API statistics. Check kscl.server.error',
        'Страница входа веб-консоли не отвечает':'Web Console login page is not responding',
        'Нет активных проблем':'No active problems',
    }.items():
        sql = sql.replace("'"+src+"'", "'"+dst+"'")
    return sql


def grafana(dashboard):
    """Translate SQL display labels and their Grafana references in lockstep."""
    def quoted(match):
        token = match[0]
        label = GRAFANA.get(token[1:-1])
        if label is None:
            return token
        quote = token[0]
        return quote + label.replace(quote, quote * 2) + quote

    def translate(obj):
        for key, value in obj.items():
            if not isinstance(value, str):
                continue
            if key in ('rawSql', 'query', 'definition'):
                obj[key] = _QUOTED.sub(quoted, value)
            elif key in ('title', 'label', 'description', 'text', 'fieldName', 'noValue', 'options', 'displayName'):
                obj[key] = GRAFANA.get(value, value)

    result = deepcopy(dashboard)
    _visit(result, translate)
    return result
