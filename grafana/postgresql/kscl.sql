\set ON_ERROR_STOP on
BEGIN;
CREATE ROLE gf_kscl LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT CONNECTION LIMIT 4;
ALTER ROLE gf_kscl SET statement_timeout = '10s';
ALTER ROLE gf_kscl SET default_transaction_read_only = on;
CREATE SCHEMA gf_kscl_data;
REVOKE ALL ON SCHEMA gf_kscl_data FROM PUBLIC;
SET LOCAL search_path = pg_catalog, public;

CREATE VIEW gf_kscl_data.servers WITH (security_barrier=true) AS
SELECT h.hostid, h.name AS server
FROM hosts h JOIN hosts_groups hg USING(hostid) JOIN hstgrp g USING(groupid)
WHERE g.name='KSCL' AND h.status=0 AND EXISTS (
  SELECT FROM items i WHERE i.hostid=h.hostid AND i.key_='kscl.server.ok' AND i.status=0
);

CREATE OR REPLACE VIEW gf_kscl_data.samples WITH (security_barrier=true) AS
SELECT s.hostid, s.server, i.key_ AS metric, u.clock, u.ns, u.value
FROM gf_kscl_data.servers s JOIN items i USING(hostid) JOIN history_uint u USING(itemid)
WHERE i.status=0 AND i.value_type=3 AND i.key_ IN (
 'kscl.fleet.online','kscl.fleet.managed','kscl.fleet.stale','kscl.fleet.uncured','kscl.fleet.grouped','kscl.fleet.visible',
 'kscl.fleet.kesl','kscl.fleet.visible_no_agent','kscl.fleet.visible_inactive','kscl.fleet.contacted_1d','kscl.fleet.contacted_7d',
 'kscl.fleet.unassigned',
 'kscl.fleet.os_windows','kscl.fleet.os_linux','kscl.fleet.os_macos','kscl.fleet.os_android','kscl.fleet.os_ios',
 'kscl.fleet.os_kaspersky','kscl.fleet.os_aurora','kscl.fleet.os_other','kscl.fleet.os_unknown',
 'kscl.attacks.devices','kscl.attacks.count','kscl.attacks.ok',
 'kscl.week.devices','kscl.week.count','kscl.week.ok','kscl.web.enabled',
 'kscl.events.found','kscl.events.attacked','kscl.events.ok','kscl.server.sync_queue_size','kscl.server.ok',
 'kscl.logins.ok','kscl.logins.omitted','kscl.logins.count','kscl.fleet.ok','kscl.totals.ok',
 'kscl.totals.found_1d','kscl.totals.found_7d','kscl.totals.found_30d',
 'kscl.web.login','kscl.web.api_expiry','kscl.web.web_expiry');

-- Never grant Grafana direct access to history_text or full KSC event bodies.
CREATE OR REPLACE VIEW gf_kscl_data.detections WITH (security_barrier=true) AS
SELECT DISTINCT ON (s.hostid,d.id) s.hostid,s.server,d.id AS event_id,d.ts,d.host,d.ip,d.path,d.detection,d.kind,d.outcome
FROM gf_kscl_data.servers s JOIN items i USING(hostid) JOIN history_text h USING(itemid)
CROSS JOIN LATERAL jsonb_to_recordset(CASE WHEN i.key_='kscl.details.rows' THEN h.value::jsonb ELSE '[]'::jsonb END)
  AS d(id text, ts bigint, host text, ip text, path text, detection text, kind text, outcome text)
WHERE i.status=0 AND i.value_type=4 AND i.key_='kscl.details.rows'
ORDER BY s.hostid,d.id,h.clock DESC,h.ns DESC;
GRANT SELECT ON gf_kscl_data.detections TO gf_kscl;

CREATE OR REPLACE VIEW gf_kscl_data.attacks WITH (security_barrier=true) AS
SELECT DISTINCT ON (s.hostid,d.id) s.hostid,s.server,d.id AS event_id,d.ts,d.host,d.ip,d.source,d.verdict,d.protocol,d.port
FROM gf_kscl_data.servers s JOIN items i USING(hostid) JOIN history_text h USING(itemid)
CROSS JOIN LATERAL jsonb_to_recordset(CASE WHEN i.key_='kscl.attacks.rows' THEN h.value::jsonb ELSE '[]'::jsonb END)
  AS d(id text, ts bigint, host text, ip text, source text, verdict text, protocol text, port text)
WHERE i.status=0 AND i.value_type=4 AND i.key_='kscl.attacks.rows'
ORDER BY s.hostid,d.id,h.clock DESC,h.ns DESC;
GRANT SELECT ON gf_kscl_data.attacks TO gf_kscl;

CREATE OR REPLACE VIEW gf_kscl_data.logins WITH (security_barrier=true) AS
SELECT DISTINCT ON (s.hostid,d.id) s.hostid,s.server,d.id AS event_id,d.ts,d."user" AS username
FROM gf_kscl_data.servers s JOIN items i USING(hostid) JOIN history_text h USING(itemid)
CROSS JOIN LATERAL jsonb_to_recordset(CASE WHEN i.key_='kscl.logins.rows' THEN h.value::jsonb ELSE '[]'::jsonb END)
  AS d(id text, ts bigint, "user" text)
WHERE i.status=0 AND i.value_type=4 AND i.key_='kscl.logins.rows'
ORDER BY s.hostid,d.id,h.clock DESC,h.ns DESC;
GRANT SELECT ON gf_kscl_data.logins TO gf_kscl;

CREATE OR REPLACE VIEW gf_kscl_data.collector WITH (security_barrier=true) AS
SELECT s.hostid,s.server,split_part(i.key_,'.',2) AS section,split_part(i.key_,'.',4) AS metric,
       u.clock,u.ns,u.value
FROM gf_kscl_data.servers s JOIN items i USING(hostid) JOIN history_uint u USING(itemid)
WHERE i.status=0 AND i.value_type=3 AND i.key_ ~ '^kscl\.[a-z]+\.collector\.(ms|bytes|requests|records|partial|last_success)$';
GRANT SELECT ON gf_kscl_data.collector TO gf_kscl;

-- Do not expose event text, operational data or mixed-host triggers.
CREATE OR REPLACE VIEW gf_kscl_data.incidents WITH (security_barrier=true) AS
SELECT DISTINCT s.hostid, s.server, e.eventid, e.clock, r.clock AS recovered,
       e.severity, t.description AS title
FROM gf_kscl_data.servers s JOIN items i USING(hostid) JOIN functions f USING(itemid)
JOIN triggers t USING(triggerid)
JOIN events e ON e.objectid=t.triggerid AND e.source=0 AND e.object=0 AND e.value=1
LEFT JOIN event_recovery er ON er.eventid=e.eventid
LEFT JOIN events r ON r.eventid=er.r_eventid
WHERE (i.key_ LIKE 'kscl.%' OR i.key_='net.tcp.service[tcp,,{$KSC.AGENT.PORT}]'
       OR EXISTS (SELECT FROM trigger_tag tag WHERE tag.triggerid=t.triggerid AND tag.tag='scope' AND tag.value='kscl-hybrid'))
AND NOT EXISTS (
 SELECT FROM functions x JOIN items j USING(itemid) WHERE x.triggerid=t.triggerid
 AND (j.hostid<>s.hostid OR (j.key_ NOT LIKE 'kscl.%' AND j.key_<>'net.tcp.service[tcp,,{$KSC.AGENT.PORT}]'
      AND NOT EXISTS (SELECT FROM trigger_tag tag WHERE tag.triggerid=t.triggerid AND tag.tag='scope' AND tag.value='kscl-hybrid'))));

-- The same status and explanation feed both the tiles and service table.
CREATE OR REPLACE FUNCTION gf_kscl_data.health(at_time bigint)
RETURNS TABLE(hostid bigint, server text, api text, console text, reason text, state int)
LANGUAGE sql STABLE SECURITY INVOKER SET search_path = pg_catalog AS $$
WITH recent AS (
  SELECT DISTINCT ON (x.hostid,x.metric) x.hostid,x.metric,x.value
  FROM gf_kscl_data.samples x
  WHERE x.metric IN ('kscl.server.ok','kscl.web.enabled','kscl.web.login')
    AND x.clock BETWEEN at_time - CASE WHEN x.metric='kscl.server.ok' THEN 420 ELSE 960 END AND at_time
  ORDER BY x.hostid,x.metric,x.clock DESC,x.ns DESC
), status AS (
  SELECT s.hostid,s.server,
    max(x.value) FILTER (WHERE x.metric='kscl.server.ok') AS api_ok,
    max(x.value) FILTER (WHERE x.metric='kscl.web.enabled') AS enabled,
    max(x.value) FILTER (WHERE x.metric='kscl.web.login') AS login_ok,
    (SELECT p.title FROM gf_kscl_data.incidents p WHERE p.hostid=s.hostid AND p.clock<=at_time
     AND (p.recovered IS NULL OR p.recovered>at_time) ORDER BY p.severity DESC,p.clock DESC LIMIT 1) AS issue
  FROM gf_kscl_data.servers s LEFT JOIN recent x USING(hostid) GROUP BY s.hostid,s.server
)
SELECT hostid, server::text,
  CASE api_ok WHEN 1 THEN 'Опрос успешен' WHEN 0 THEN 'Ошибка опроса' ELSE 'Нет данных' END,
  CASE WHEN enabled=0 THEN 'Не проверяется' WHEN login_ok=1 THEN 'Доступна' WHEN login_ok=0 THEN 'Недоступна' ELSE 'Нет данных' END,
  CASE WHEN api_ok IS NULL THEN 'Нет свежего ответа сборщика Open API'
       WHEN api_ok=0 THEN 'Не получена статистика через Open API. Проверьте kscl.server.error'
       WHEN enabled IS DISTINCT FROM 0 AND login_ok=0 THEN 'Страница входа веб-консоли не отвечает'
       ELSE coalesce(issue,'Нет активных проблем') END,
  CASE WHEN api_ok IS NULL THEN 2 WHEN api_ok=0 THEN 0 WHEN enabled IS DISTINCT FROM 0 AND login_ok=0 THEN 3
       WHEN issue IS NOT NULL THEN 4 ELSE 1 END
FROM status
$$;
REVOKE ALL ON FUNCTION gf_kscl_data.health(bigint) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION gf_kscl_data.health(bigint) TO gf_kscl;
GRANT USAGE ON SCHEMA gf_kscl_data TO gf_kscl;
GRANT SELECT ON gf_kscl_data.servers, gf_kscl_data.samples, gf_kscl_data.incidents TO gf_kscl;
COMMIT;
