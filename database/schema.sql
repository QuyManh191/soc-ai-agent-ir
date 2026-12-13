-- Nhật ký sự cố của hệ thống, chạy trong container soc-postgres (postgres:16), database/user "soc".
--   docker exec -i soc-postgres psql -U soc -d soc < schema.sql

ALTER DATABASE soc SET timezone TO 'Asia/Ho_Chi_Minh';

CREATE TABLE IF NOT EXISTS incidents (
    id               SERIAL PRIMARY KEY,
    alert_time       TIMESTAMPTZ,             -- thời điểm Wazuh sinh cảnh báo
    received_at      TIMESTAMPTZ DEFAULT now(), -- thời điểm n8n ghi sự cố, sau khi Agent phân tích xong
    rule_id          TEXT,
    rule_level       INT,
    rule_description TEXT,
    agent_name       TEXT,
    computer         TEXT,
    mitre_ids        TEXT,
    registry_key     TEXT,
    registry_value   TEXT,
    report           TEXT,                    -- báo cáo đầy đủ của AI Agent
    proposed_action  TEXT,                    -- delete_registry_value | notify_only
    needs_approval   BOOLEAN,
    decision         TEXT,                    -- pending | approved | rejected | notify_only
    decided_at       TIMESTAMPTZ,
    ar_status        TEXT,                    -- SUCCESS | FAILED
    ar_verified_at   TIMESTAMPTZ
);

-- Node "Ghi lại incident" KHÔNG được map các cột id, received_at, decided_at, ar_status, ar_verified_at.
-- Nếu lỡ map id = 0 gây trùng khóa: TRUNCATE incidents RESTART IDENTITY;

CREATE OR REPLACE VIEW v_incidents AS
SELECT
    id,
    to_char(alert_time, 'YYYY-MM-DD HH24:MI:SS') AS gio_canh_bao,
    rule_id,
    agent_name,
    mitre_ids,
    proposed_action,
    decision,
    ar_status,
    received_at    - alert_time  AS t_phan_tich,
    decided_at     - received_at AS t_cho_duyet,
    ar_verified_at - decided_at  AS t_thuc_thi
FROM incidents
ORDER BY id;
