# Каталог параметров KSCL

Каталог гибридного шаблона Zabbix 7.0. [Установка и схема](README.ru.md).

## Элементы (245)

| Ключ | Назначение | Источник |
|---|---|---|
| `agent.ping` | Agent 2: доступность | `ZABBIX_ACTIVE` |
| `agent.version` | Agent 2: версия | `ZABBIX_ACTIVE` |
| `icmpping[{HOST.HOST},3,200,,500]` | ICMP с сервера Zabbix | `SIMPLE` |
| `kscl.archive.added` | KSCL archive: added | `kscl.get.archive` |
| `kscl.archive.lag` | KSCL archive: lag | `kscl.get.archive` |
| `kscl.archive.ok` | KSCL archive: ok | `kscl.get.archive` |
| `kscl.archive.stored` | KSCL archive: stored | `kscl.get.archive` |
| `kscl.archive.through` | KSCL archive: through | `kscl.get.archive` |
| `kscl.attacks.collector.bytes` | Сборщик: Сетевые атаки за 24 часа: Байты ответов | `kscl.get.attacks` |
| `kscl.attacks.collector.last_success` | Сборщик: Сетевые атаки за 24 часа: Последний успех | `kscl.get.attacks` |
| `kscl.attacks.collector.ms` | Сборщик: Сетевые атаки за 24 часа: Длительность | `kscl.get.attacks` |
| `kscl.attacks.collector.partial` | Сборщик: Сетевые атаки за 24 часа: Ошибка или неполные данные | `kscl.get.attacks` |
| `kscl.attacks.collector.records` | Сборщик: Сетевые атаки за 24 часа: Получено записей | `kscl.get.attacks` |
| `kscl.attacks.collector.requests` | Сборщик: Сетевые атаки за 24 часа: Запросы HTTP | `kscl.get.attacks` |
| `kscl.attacks.count` | Сетевые атаки за 24 часа: Количество атак | `kscl.get.attacks` |
| `kscl.attacks.devices` | Сетевые атаки за 24 часа: Атакованные устройства | `kscl.get.attacks` |
| `kscl.attacks.error` | Сетевые атаки за 24 часа: Последняя ошибка сбора | `kscl.get.attacks` |
| `kscl.attacks.ok` | Сетевые атаки за 24 часа: Успешный опрос | `kscl.get.attacks` |
| `kscl.attacks.rows` | Сетевые атаки за 24 часа: Последние обнаружения | `kscl.get.attacks` |
| `kscl.details.collector.bytes` | Сборщик: Детали обнаружений: Байты ответов | `kscl.get.details` |
| `kscl.details.collector.last_success` | Сборщик: Детали обнаружений: Последний успех | `kscl.get.details` |
| `kscl.details.collector.ms` | Сборщик: Детали обнаружений: Длительность | `kscl.get.details` |
| `kscl.details.collector.partial` | Сборщик: Детали обнаружений: Ошибка или неполные данные | `kscl.get.details` |
| `kscl.details.collector.records` | Сборщик: Детали обнаружений: Получено записей | `kscl.get.details` |
| `kscl.details.collector.requests` | Сборщик: Детали обнаружений: Запросы HTTP | `kscl.get.details` |
| `kscl.details.error` | Детали обнаружений: Последняя ошибка сбора | `kscl.get.details` |
| `kscl.details.ok` | Детали обнаружений: Успешный опрос | `kscl.get.details` |
| `kscl.details.omitted` | Детали обнаружений: Записи вне снимка | `kscl.get.details` |
| `kscl.details.rows` | Детали обнаружений: Последние обнаружения | `kscl.get.details` |
| `kscl.events.adware` | События: Рекламные программы | `kscl.get.events` |
| `kscl.events.affected` | События: Затронуто устройств | `kscl.get.events` |
| `kscl.events.attack` | События: Атаки | `kscl.get.events` |
| `kscl.events.attacked` | События: Устройства с сетевыми атаками | `kscl.get.events` |
| `kscl.events.backdoor` | События: Бэкдоры | `kscl.get.events` |
| `kscl.events.behavioral` | События: Поведенческие обнаружения | `kscl.get.events` |
| `kscl.events.collector.bytes` | Сборщик: События: Байты ответов | `kscl.get.events` |
| `kscl.events.collector.last_success` | Сборщик: События: Последний успех | `kscl.get.events` |
| `kscl.events.collector.ms` | Сборщик: События: Длительность | `kscl.get.events` |
| `kscl.events.collector.partial` | Сборщик: События: Ошибка или неполные данные | `kscl.get.events` |
| `kscl.events.collector.records` | Сборщик: События: Получено записей | `kscl.get.events` |
| `kscl.events.collector.requests` | Сборщик: События: Запросы HTTP | `kscl.get.events` |
| `kscl.events.critical` | События: Критические записи | `kscl.get.events` |
| `kscl.events.cured` | События: Вылечено | `kscl.get.events` |
| `kscl.events.deleted` | События: Удалено | `kscl.get.events` |
| `kscl.events.error` | События: Последняя ошибка сбора | `kscl.get.events` |
| `kscl.events.errors` | События: Ошибки | `kscl.get.events` |
| `kscl.events.found` | События: Обнаружения | `kscl.get.events` |
| `kscl.events.mallink` | События: Вредоносные ссылки | `kscl.get.events` |
| `kscl.events.malware` | События: Вредоносное ПО | `kscl.get.events` |
| `kscl.events.notcured` | События: Ошибки лечения | `kscl.get.events` |
| `kscl.events.notvirus` | События: Не вирус | `kscl.get.events` |
| `kscl.events.ok` | События: Успешный опрос | `kscl.get.events` |
| `kscl.events.other` | События: Прочие обнаружения | `kscl.get.events` |
| `kscl.events.packed` | События: Упакованные объекты | `kscl.get.events` |
| `kscl.events.phishing` | События: Фишинг | `kscl.get.events` |
| `kscl.events.pornware` | События: Порнографические программы | `kscl.get.events` |
| `kscl.events.quarantined` | События: Карантин | `kscl.get.events` |
| `kscl.events.riskware` | События: Потенциально опасные программы | `kscl.get.events` |
| `kscl.events.suspicious` | События: Подозрительные объекты | `kscl.get.events` |
| `kscl.events.trojan` | События: Троянские программы | `kscl.get.events` |
| `kscl.events.virus` | События: Вирусы | `kscl.get.events` |
| `kscl.events.worm` | События: Черви | `kscl.get.events` |
| `kscl.fleet.collector.bytes` | Сборщик: Устройства: Байты ответов | `kscl.get.fleet` |
| `kscl.fleet.collector.last_success` | Сборщик: Устройства: Последний успех | `kscl.get.fleet` |
| `kscl.fleet.collector.ms` | Сборщик: Устройства: Длительность | `kscl.get.fleet` |
| `kscl.fleet.collector.partial` | Сборщик: Устройства: Ошибка или неполные данные | `kscl.get.fleet` |
| `kscl.fleet.collector.records` | Сборщик: Устройства: Получено записей | `kscl.get.fleet` |
| `kscl.fleet.collector.requests` | Сборщик: Устройства: Запросы HTTP | `kscl.get.fleet` |
| `kscl.fleet.contacted_1d` | Устройства: Выходили на связь за 24 часа | `kscl.get.fleet` |
| `kscl.fleet.contacted_7d` | Устройства: Выходили на связь за 7 дней | `kscl.get.fleet` |
| `kscl.fleet.critical` | Устройства: Критический статус | `kscl.get.fleet` |
| `kscl.fleet.error` | Устройства: Последняя ошибка сбора | `kscl.get.fleet` |
| `kscl.fleet.grouped` | Устройства: Записи в группах | `kscl.get.fleet` |
| `kscl.fleet.kesl` | Устройства: Всего устройств с KESL | `kscl.get.fleet` |
| `kscl.fleet.managed` | Устройства: Всего устройств с агентом KSC | `kscl.get.fleet` |
| `kscl.fleet.ok` | Устройства: Успешный опрос | `kscl.get.fleet` |
| `kscl.fleet.online` | Устройства: Агенты на связи | `kscl.get.fleet` |
| `kscl.fleet.os_android` | Устройства: Android | `kscl.get.fleet` |
| `kscl.fleet.os_aurora` | Устройства: Аврора | `kscl.get.fleet` |
| `kscl.fleet.os_ios` | Устройства: iOS | `kscl.get.fleet` |
| `kscl.fleet.os_kaspersky` | Устройства: KasperskyOS | `kscl.get.fleet` |
| `kscl.fleet.os_linux` | Устройства: Linux | `kscl.get.fleet` |
| `kscl.fleet.os_macos` | Устройства: macOS | `kscl.get.fleet` |
| `kscl.fleet.os_other` | Устройства: Другие ОС | `kscl.get.fleet` |
| `kscl.fleet.os_unknown` | Устройства: ОС не определена | `kscl.get.fleet` |
| `kscl.fleet.os_windows` | Устройства: Windows (NT) | `kscl.get.fleet` |
| `kscl.fleet.stale` | Устройства: Устаревшие базы | `kscl.get.fleet` |
| `kscl.fleet.stale_pct` | Устройства: Доля доступных с устаревшими базами | `kscl.get.fleet` |
| `kscl.fleet.unassigned` | Устройства: Нераспределённые устройства | `kscl.get.fleet` |
| `kscl.fleet.uncured` | Устройства: Не обработано | `kscl.get.fleet` |
| `kscl.fleet.unknown_bases` | Устройства: Неизвестная дата баз | `kscl.get.fleet` |
| `kscl.fleet.unknown_rtp` | Устройства: Неизвестное состояние защиты | `kscl.get.fleet` |
| `kscl.fleet.unprotected` | Устройства: Без защиты | `kscl.get.fleet` |
| `kscl.fleet.unprotected_pct` | Устройства: Доля доступных без защиты | `kscl.get.fleet` |
| `kscl.fleet.visible` | Устройства: Видимы по данным KSCL | `kscl.get.fleet` |
| `kscl.fleet.visible_inactive` | Устройства: Видимые с неактивным агентом KSC | `kscl.get.fleet` |
| `kscl.fleet.visible_no_agent` | Устройства: Видимые без агента KSC | `kscl.get.fleet` |
| `kscl.fleet.warning` | Устройства: Предупреждение | `kscl.get.fleet` |
| `kscl.get.archive` | KSCL archive batch | `ZABBIX_ACTIVE` |
| `kscl.get.attacks` | Получение данных: Сетевые атаки за 24 часа | `ZABBIX_ACTIVE` |
| `kscl.get.details` | Получение данных: Детали обнаружений | `ZABBIX_ACTIVE` |
| `kscl.get.events` | Получение данных: События | `ZABBIX_ACTIVE` |
| `kscl.get.fleet` | Получение данных: Устройства | `ZABBIX_ACTIVE` |
| `kscl.get.jobs` | Получение данных: Задачи | `ZABBIX_ACTIVE` |
| `kscl.get.licenses` | Получение данных: Лицензии | `ZABBIX_ACTIVE` |
| `kscl.get.logins` | Получение данных: Подключения пользователей к KSCL | `ZABBIX_ACTIVE` |
| `kscl.get.pending` | Разделы в ожидании | `ZABBIX_ACTIVE` |
| `kscl.get.readiness` | Готовность локального API | `ZABBIX_ACTIVE` |
| `kscl.get.retries` | Повторы после отказа | `ZABBIX_ACTIVE` |
| `kscl.get.server` | Получение данных: Сервер | `ZABBIX_ACTIVE` |
| `kscl.get.totals` | Получение данных: Статистика угроз | `ZABBIX_ACTIVE` |
| `kscl.get.web` | Получение данных: Веб-консоль и TLS | `ZABBIX_ACTIVE` |
| `kscl.get.week` | Получение данных: Сетевые атаки за 7 дней | `ZABBIX_ACTIVE` |
| `kscl.jobs.backups` | Задачи: Задачи резервирования | `kscl.get.jobs` |
| `kscl.jobs.collector.bytes` | Сборщик: Задачи: Байты ответов | `kscl.get.jobs` |
| `kscl.jobs.collector.last_success` | Сборщик: Задачи: Последний успех | `kscl.get.jobs` |
| `kscl.jobs.collector.ms` | Сборщик: Задачи: Длительность | `kscl.get.jobs` |
| `kscl.jobs.collector.partial` | Сборщик: Задачи: Ошибка или неполные данные | `kscl.get.jobs` |
| `kscl.jobs.collector.records` | Сборщик: Задачи: Получено записей | `kscl.get.jobs` |
| `kscl.jobs.collector.requests` | Сборщик: Задачи: Запросы HTTP | `kscl.get.jobs` |
| `kscl.jobs.error` | Задачи: Последняя ошибка сбора | `kscl.get.jobs` |
| `kscl.jobs.ok` | Задачи: Успешный опрос | `kscl.get.jobs` |
| `kscl.licenses.collector.bytes` | Сборщик: Лицензии: Байты ответов | `kscl.get.licenses` |
| `kscl.licenses.collector.last_success` | Сборщик: Лицензии: Последний успех | `kscl.get.licenses` |
| `kscl.licenses.collector.ms` | Сборщик: Лицензии: Длительность | `kscl.get.licenses` |
| `kscl.licenses.collector.partial` | Сборщик: Лицензии: Ошибка или неполные данные | `kscl.get.licenses` |
| `kscl.licenses.collector.records` | Сборщик: Лицензии: Получено записей | `kscl.get.licenses` |
| `kscl.licenses.collector.requests` | Сборщик: Лицензии: Запросы HTTP | `kscl.get.licenses` |
| `kscl.licenses.error` | Лицензии: Последняя ошибка сбора | `kscl.get.licenses` |
| `kscl.licenses.ok` | Лицензии: Успешный опрос | `kscl.get.licenses` |
| `kscl.licenses.total` | Лицензии: Известные ключи | `kscl.get.licenses` |
| `kscl.logins.collector.bytes` | Сборщик: Подключения пользователей к KSCL: Байты ответов | `kscl.get.logins` |
| `kscl.logins.collector.last_success` | Сборщик: Подключения пользователей к KSCL: Последний успех | `kscl.get.logins` |
| `kscl.logins.collector.ms` | Сборщик: Подключения пользователей к KSCL: Длительность | `kscl.get.logins` |
| `kscl.logins.collector.partial` | Сборщик: Подключения пользователей к KSCL: Ошибка или неполные данные | `kscl.get.logins` |
| `kscl.logins.collector.records` | Сборщик: Подключения пользователей к KSCL: Получено записей | `kscl.get.logins` |
| `kscl.logins.collector.requests` | Сборщик: Подключения пользователей к KSCL: Запросы HTTP | `kscl.get.logins` |
| `kscl.logins.count` | Подключения пользователей к KSCL: За сутки | `kscl.get.logins` |
| `kscl.logins.error` | Подключения пользователей к KSCL: Последняя ошибка сбора | `kscl.get.logins` |
| `kscl.logins.ok` | Подключения пользователей к KSCL: Успешный опрос | `kscl.get.logins` |
| `kscl.logins.omitted` | Подключения пользователей к KSCL: Записей вне снимка | `kscl.get.logins` |
| `kscl.logins.rows` | Подключения пользователей к KSCL: Журнал | `kscl.get.logins` |
| `kscl.remote.login` | Web Console · форма входа | `HTTP_AGENT` |
| `kscl.server.accepts_failed` | Сервер: Ошибки приёма TCP | `kscl.get.server` |
| `kscl.server.accepts_total` | Сервер: Принято соединений TCP | `kscl.get.server` |
| `kscl.server.all_cons_cnt` | Сервер: Все соединения | `kscl.get.server` |
| `kscl.server.blocked` | Сервер: Добавление устройств запрещено | `kscl.get.server` |
| `kscl.server.collector.bytes` | Сборщик: Сервер: Байты ответов | `kscl.get.server` |
| `kscl.server.collector.last_success` | Сборщик: Сервер: Последний успех | `kscl.get.server` |
| `kscl.server.collector.ms` | Сборщик: Сервер: Длительность | `kscl.get.server` |
| `kscl.server.collector.partial` | Сборщик: Сервер: Ошибка или неполные данные | `kscl.get.server` |
| `kscl.server.collector.records` | Сборщик: Сервер: Получено записей | `kscl.get.server` |
| `kscl.server.collector.requests` | Сборщик: Сервер: Запросы HTTP | `kscl.get.server` |
| `kscl.server.ctlngt_cons_cnt` | Сервер: Контролируемые соединения агентов | `kscl.get.server` |
| `kscl.server.error` | Сервер: Последняя ошибка сбора | `kscl.get.server` |
| `kscl.server.eventbulks_cnt` | Сервер: Пакеты событий | `kscl.get.server` |
| `kscl.server.eventbulks_error_cnt` | Сервер: Ошибки обработки пакетов | `kscl.get.server` |
| `kscl.server.eventbulks_rejected_cnt` | Сервер: Отклонённые пакеты | `kscl.get.server` |
| `kscl.server.events_cnt` | Сервер: Получено событий | `kscl.get.server` |
| `kscl.server.events_error_cnt` | Сервер: Ошибки обработки событий | `kscl.get.server` |
| `kscl.server.events_rejected_cnt` | Сервер: Отклонено событий | `kscl.get.server` |
| `kscl.server.get_chunk_requests_rejected` | Сервер: Отклонённые запросы фрагментов | `kscl.get.server` |
| `kscl.server.get_chunk_requests_total` | Сервер: Запросы фрагментов файлов | `kscl.get.server` |
| `kscl.server.nag_cons_cnt` | Сервер: Соединения агентов | `kscl.get.server` |
| `kscl.server.oapi_threads_cnt` | Сервер: Потоки Open API | `kscl.get.server` |
| `kscl.server.oapi_threads_max_cnt` | Сервер: Максимум потоков Open API | `kscl.get.server` |
| `kscl.server.ok` | Сервер: Успешный опрос | `kscl.get.server` |
| `kscl.server.ping_cnt` | Сервер: Получено сигналов | `kscl.get.server` |
| `kscl.server.ping_error_cnt` | Сервер: Ошибки сигналов | `kscl.get.server` |
| `kscl.server.ping_rejected_cnt` | Сервер: Отклонено сигналов | `kscl.get.server` |
| `kscl.server.suitable_lic_cnt` | Сервер: Действующие ключи | `kscl.get.server` |
| `kscl.server.sync_cnt` | Сервер: Попытки синхронизации | `kscl.get.server` |
| `kscl.server.sync_queue_size` | Сервер: Очередь синхронизации | `kscl.get.server` |
| `kscl.server.sync_real_cnt` | Сервер: Фактические синхронизации | `kscl.get.server` |
| `kscl.server.sync_suc_cnt` | Сервер: Успешные синхронизации | `kscl.get.server` |
| `kscl.server.total_hosts_count` | Сервер: Активные устройства | `kscl.get.server` |
| `kscl.server.virt_server_count` | Сервер: Виртуальные серверы | `kscl.get.server` |
| `kscl.totals.collector.bytes` | Сборщик: Статистика угроз: Байты ответов | `kscl.get.totals` |
| `kscl.totals.collector.last_success` | Сборщик: Статистика угроз: Последний успех | `kscl.get.totals` |
| `kscl.totals.collector.ms` | Сборщик: Статистика угроз: Длительность | `kscl.get.totals` |
| `kscl.totals.collector.partial` | Сборщик: Статистика угроз: Ошибка или неполные данные | `kscl.get.totals` |
| `kscl.totals.collector.records` | Сборщик: Статистика угроз: Получено записей | `kscl.get.totals` |
| `kscl.totals.collector.requests` | Сборщик: Статистика угроз: Запросы HTTP | `kscl.get.totals` |
| `kscl.totals.error` | Статистика угроз: Последняя ошибка сбора | `kscl.get.totals` |
| `kscl.totals.found_1d` | Статистика угроз: Обнаружения за сутки | `kscl.get.totals` |
| `kscl.totals.found_7d` | Статистика угроз: Обнаружения за 7 дней | `kscl.get.totals` |
| `kscl.totals.found_30d` | Статистика угроз: Обнаружения за 30 дней | `kscl.get.totals` |
| `kscl.totals.ok` | Статистика угроз: Успешный опрос | `kscl.get.totals` |
| `kscl.web.api_expiry` | Веб-консоль и TLS: Окончание сертификата Open API | `kscl.get.web` |
| `kscl.web.collector.bytes` | Сборщик: Веб-консоль и TLS: Байты ответов | `kscl.get.web` |
| `kscl.web.collector.last_success` | Сборщик: Веб-консоль и TLS: Последний успех | `kscl.get.web` |
| `kscl.web.collector.ms` | Сборщик: Веб-консоль и TLS: Длительность | `kscl.get.web` |
| `kscl.web.collector.partial` | Сборщик: Веб-консоль и TLS: Ошибка или неполные данные | `kscl.get.web` |
| `kscl.web.collector.records` | Сборщик: Веб-консоль и TLS: Получено записей | `kscl.get.web` |
| `kscl.web.collector.requests` | Сборщик: Веб-консоль и TLS: Запросы HTTP | `kscl.get.web` |
| `kscl.web.enabled` | Веб-консоль и TLS: Проверка включена | `kscl.get.web` |
| `kscl.web.error` | Веб-консоль и TLS: Последняя ошибка сбора | `kscl.get.web` |
| `kscl.web.login` | Веб-консоль и TLS: Страница входа доступна | `kscl.get.web` |
| `kscl.web.ok` | Веб-консоль и TLS: Успешный опрос | `kscl.get.web` |
| `kscl.web.web_expiry` | Веб-консоль и TLS: Окончание сертификата веб-консоли | `kscl.get.web` |
| `kscl.week.collector.bytes` | Сборщик: Сетевые атаки за 7 дней: Байты ответов | `kscl.get.week` |
| `kscl.week.collector.last_success` | Сборщик: Сетевые атаки за 7 дней: Последний успех | `kscl.get.week` |
| `kscl.week.collector.ms` | Сборщик: Сетевые атаки за 7 дней: Длительность | `kscl.get.week` |
| `kscl.week.collector.partial` | Сборщик: Сетевые атаки за 7 дней: Ошибка или неполные данные | `kscl.get.week` |
| `kscl.week.collector.records` | Сборщик: Сетевые атаки за 7 дней: Получено записей | `kscl.get.week` |
| `kscl.week.collector.requests` | Сборщик: Сетевые атаки за 7 дней: Запросы HTTP | `kscl.get.week` |
| `kscl.week.count` | Сетевые атаки за 7 дней: Количество атак | `kscl.get.week` |
| `kscl.week.devices` | Сетевые атаки за 7 дней: Атакованные устройства | `kscl.get.week` |
| `kscl.week.error` | Сетевые атаки за 7 дней: Последняя ошибка сбора | `kscl.get.week` |
| `kscl.week.ok` | Сетевые атаки за 7 дней: Успешный опрос | `kscl.get.week` |
| `net.tcp.port[127.0.0.1,443]` | Перенаправление HTTPS: TCP 443 | `ZABBIX_ACTIVE` |
| `net.tcp.port[127.0.0.1,2001]` | Плагины Web Console: TCP 2001 | `ZABBIX_ACTIVE` |
| `net.tcp.port[127.0.0.1,2003]` | Управление Web Console: TCP 2003 | `ZABBIX_ACTIVE` |
| `net.tcp.port[127.0.0.1,2005]` | Web Console: TCP 2005 | `ZABBIX_ACTIVE` |
| `net.tcp.port[127.0.0.1,4150]` | Очередь Web Console: TCP 4150 | `ZABBIX_ACTIVE` |
| `net.tcp.port[127.0.0.1,4151]` | Очередь Web Console: TCP 4151 | `ZABBIX_ACTIVE` |
| `net.tcp.port[127.0.0.1,4152]` | Очередь Web Console: TCP 4152 | `ZABBIX_ACTIVE` |
| `net.tcp.port[127.0.0.1,4222]` | NATS Web Console: TCP 4222 | `ZABBIX_ACTIVE` |
| `net.tcp.port[127.0.0.1,8060]` | Веб-сервер KSCL: TCP 8060 | `ZABBIX_ACTIVE` |
| `net.tcp.port[127.0.0.1,8061]` | Веб-сервер KSCL: TCP 8061 | `ZABBIX_ACTIVE` |
| `net.tcp.port[127.0.0.1,8080]` | Web Console: TCP 8080 | `ZABBIX_ACTIVE` |
| `net.tcp.port[127.0.0.1,13000]` | Локальный порт агентов | `ZABBIX_ACTIVE` |
| `net.tcp.port[127.0.0.1,13291]` | Сервер администрирования: TCP 13291 | `ZABBIX_ACTIVE` |
| `net.tcp.port[127.0.0.1,13292]` | Мобильные устройства · TCP 13292 | `ZABBIX_ACTIVE` |
| `net.tcp.port[127.0.0.1,13299]` | Сервер администрирования: TCP 13299 | `ZABBIX_ACTIVE` |
| `net.tcp.port[127.0.0.1,14000]` | Сервер администрирования: TCP 14000 | `ZABBIX_ACTIVE` |
| `net.tcp.port[127.0.0.1,17000]` | Прокси активации: TCP 17000 | `ZABBIX_ACTIVE` |
| `net.tcp.port[127.0.0.1,19170]` | Сервер администрирования: TCP 19170 | `ZABBIX_ACTIVE` |
| `net.tcp.service[tcp,{HOST.HOST},443]` | Внешний TCP · 443 | `SIMPLE` |
| `net.tcp.service[tcp,{HOST.HOST},8080]` | Внешний TCP · 8080 | `SIMPLE` |
| `net.tcp.service[tcp,{HOST.HOST},13000]` | Внешний TCP · 13000 | `SIMPLE` |
| `net.tcp.service[tcp,{HOST.HOST},13292]` | Мобильные устройства · 13292 | `SIMPLE` |
| `net.tcp.service[tcp,{HOST.HOST},13299]` | Внешний TCP · 13299 | `SIMPLE` |
| `system.uptime` | OS uptime | `ZABBIX_ACTIVE` |
| `systemd.unit.info[kaspersky_web_redirect.service,ActiveState]` | Перенаправление HTTPS | `ZABBIX_ACTIVE` |
| `systemd.unit.info[klactprx_srv.service,ActiveState]` | Прокси активации | `ZABBIX_ACTIVE` |
| `systemd.unit.info[kladminserver_srv.service,ActiveState]` | Состояние службы kladminserver_srv | `ZABBIX_ACTIVE` |
| `systemd.unit.info[klnagent_srv.service,ActiveState]` | Агент администрирования | `ZABBIX_ACTIVE` |
| `systemd.unit.info[klwebsrv_srv.service,ActiveState]` | Веб-сервер KSCL | `ZABBIX_ACTIVE` |
| `systemd.unit.info[KSCSvcWebConsole.service,ActiveState]` | Служба Web Console | `ZABBIX_ACTIVE` |
| `systemd.unit.info[KSCWebConsole.service,ActiveState]` | Web Console | `ZABBIX_ACTIVE` |
| `systemd.unit.info[KSCWebConsoleManagement.service,ActiveState]` | Управление Web Console | `ZABBIX_ACTIVE` |
| `systemd.unit.info[KSCWebConsoleMessageQueue.service,ActiveState]` | Очередь Web Console | `ZABBIX_ACTIVE` |
| `systemd.unit.info[KSCWebConsoleNATS.service,ActiveState]` | NATS Web Console | `ZABBIX_ACTIVE` |
| `systemd.unit.info[KSCWebConsolePlugin.service,ActiveState]` | Плагины Web Console | `ZABBIX_ACTIVE` |

## Правила LLD (5)

| Ключ | Назначение | Источник |
|---|---|---|
| `kscl.get.discovery.ports` | KSCL extra ports | `ZABBIX_ACTIVE` |
| `kscl.get.discovery.services` | KSCL extra services | `ZABBIX_ACTIVE` |
| `kscl.jobs.discovery` | Обнаружение задач | `kscl.get.jobs` |
| `kscl.keys.discovery` | Обнаружение лицензий | `kscl.get.licenses` |
| `kscl.nodes.discovery` | Обнаружение устройств | `kscl.get.fleet` |

## Прототипы: kscl.get.discovery.ports (1)

| Ключ | Назначение | Источник |
|---|---|---|
| `net.tcp.port[127.0.0.1,{#PORT}]` | TCP {#PORT} | `ZABBIX_ACTIVE` |

## Прототипы: kscl.get.discovery.services (1)

| Ключ | Назначение | Источник |
|---|---|---|
| `systemd.unit.info[{#UNIT}.service,ActiveState]` | Service {#UNIT} | `ZABBIX_ACTIVE` |

## Прототипы: kscl.jobs.discovery (2)

| Ключ | Назначение | Источник |
|---|---|---|
| `kscl.jobs.state[{#ID}]` | Задача {#NAME}: результат | `kscl.get.jobs` |
| `kscl.jobs.success[{#ID}]` | Задача {#NAME}: последний успех | `kscl.get.jobs` |

## Прототипы: kscl.keys.discovery (5)

| Ключ | Назначение | Источник |
|---|---|---|
| `kscl.keys.eligible[{#ID}]` | Лицензия {#NAME}: контроль истечения | `kscl.get.licenses` |
| `kscl.keys.expiry[{#ID}]` | Лицензия {#NAME}: дата окончания | `kscl.get.licenses` |
| `kscl.keys.kind[{#ID}]` | Лицензия {#NAME}: тип | `kscl.get.licenses` |
| `kscl.keys.primary[{#ID}]` | Лицензия {#NAME}: используется сервером | `kscl.get.licenses` |
| `kscl.keys.used[{#ID}]` | Лицензия {#NAME}: активных назначений | `kscl.get.licenses` |

## Прототипы: kscl.nodes.discovery (5)

| Ключ | Назначение | Источник |
|---|---|---|
| `kscl.nodes.bases[{#ID}]` | Устройство {#NAME}: дата выпуска баз | `kscl.get.fleet` |
| `kscl.nodes.last[{#ID}]` | Устройство {#NAME}: последний контакт | `kscl.get.fleet` |
| `kscl.nodes.online[{#ID}]` | Устройство {#NAME}: на связи | `kscl.get.fleet` |
| `kscl.nodes.rtp[{#ID}]` | Устройство {#NAME}: защита | `kscl.get.fleet` |
| `kscl.nodes.uncured[{#ID}]` | Устройство {#NAME}: необработанные объекты | `kscl.get.fleet` |
