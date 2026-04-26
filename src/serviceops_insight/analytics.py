from __future__ import annotations

import csv
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any


EXECUTIVE_SUMMARY_SQL = """
WITH ticket_scores AS (
    SELECT
        ticket_id,
        CASE WHEN resolved_at IS NOT NULL THEN 1 ELSE 0 END AS resolved_flag,
        CASE severity
            WHEN 'P1' THEN 4
            WHEN 'P2' THEN 12
            WHEN 'P3' THEN 48
            ELSE 72
        END AS sla_hours,
        ((julianday(COALESCE(resolved_at, CURRENT_TIMESTAMP)) - julianday(created_at)) * 24.0) AS lifecycle_hours,
        first_contact_resolved,
        satisfaction_score,
        queue_wait_seconds
    FROM support_tickets
)
SELECT
    COUNT(*) AS tickets_opened,
    SUM(resolved_flag) AS tickets_resolved,
    ROUND(100.0 * SUM(CASE WHEN resolved_flag = 1 AND lifecycle_hours <= sla_hours THEN 1 ELSE 0 END) / NULLIF(SUM(resolved_flag), 0), 1) AS sla_met_pct,
    ROUND(100.0 * AVG(first_contact_resolved), 1) AS first_contact_resolution_pct,
    ROUND(AVG(queue_wait_seconds) / 60.0, 2) AS avg_queue_wait_minutes,
    ROUND(AVG(satisfaction_score), 2) AS avg_csat,
    (SELECT COUNT(*) FROM deliveries WHERE status IN ('Failed', 'Rescheduled', 'Cancelled')) AS delivery_exceptions,
    (SELECT COUNT(*) FROM support_tickets WHERE status IN ('Open', 'Escalated')) AS open_backlog
FROM ticket_scores;
"""


DAILY_SERVICE_METRICS_SQL = """
WITH ticket_lifecycle AS (
    SELECT
        ticket_id,
        DATE(created_at) AS service_date,
        severity,
        status,
        assigned_team,
        CASE WHEN resolved_at IS NOT NULL THEN 1 ELSE 0 END AS resolved_flag,
        ((julianday(COALESCE(resolved_at, CURRENT_TIMESTAMP)) - julianday(created_at)) * 24.0) AS lifecycle_hours,
        CASE severity
            WHEN 'P1' THEN 4
            WHEN 'P2' THEN 12
            WHEN 'P3' THEN 48
            ELSE 72
        END AS sla_hours,
        first_contact_resolved,
        satisfaction_score,
        queue_wait_seconds,
        reopen_count
    FROM support_tickets
),
scored AS (
    SELECT
        *,
        CASE WHEN resolved_flag = 1 AND lifecycle_hours <= sla_hours THEN 1 ELSE 0 END AS sla_met
    FROM ticket_lifecycle
)
SELECT
    service_date,
    COUNT(*) AS opened_tickets,
    SUM(resolved_flag) AS resolved_tickets,
    ROUND(100.0 * SUM(sla_met) / NULLIF(SUM(resolved_flag), 0), 1) AS sla_met_pct,
    ROUND(100.0 * AVG(first_contact_resolved), 1) AS first_contact_resolution_pct,
    ROUND(AVG(queue_wait_seconds) / 60.0, 2) AS avg_queue_wait_minutes,
    ROUND(AVG(satisfaction_score), 2) AS avg_csat,
    SUM(reopen_count) AS reopened_count
FROM scored
GROUP BY service_date
ORDER BY service_date;
"""


TEAM_PERFORMANCE_SQL = """
WITH team_scores AS (
    SELECT
        assigned_team,
        ticket_id,
        CASE WHEN resolved_at IS NOT NULL THEN 1 ELSE 0 END AS resolved_flag,
        ((julianday(COALESCE(resolved_at, CURRENT_TIMESTAMP)) - julianday(created_at)) * 24.0) AS lifecycle_hours,
        CASE severity
            WHEN 'P1' THEN 4
            WHEN 'P2' THEN 12
            WHEN 'P3' THEN 48
            ELSE 72
        END AS sla_hours,
        first_contact_resolved,
        satisfaction_score,
        reopen_count
    FROM support_tickets
),
aggregated AS (
    SELECT
        assigned_team,
        COUNT(*) AS ticket_count,
        SUM(resolved_flag) AS resolved_tickets,
        ROUND(AVG(CASE WHEN resolved_flag = 1 THEN lifecycle_hours END), 2) AS avg_resolution_hours,
        ROUND(100.0 * SUM(CASE WHEN resolved_flag = 1 AND lifecycle_hours <= sla_hours THEN 1 ELSE 0 END) / NULLIF(SUM(resolved_flag), 0), 1) AS sla_met_pct,
        ROUND(100.0 * AVG(first_contact_resolved), 1) AS first_contact_resolution_pct,
        ROUND(AVG(satisfaction_score), 2) AS avg_csat,
        SUM(reopen_count) AS reopened_count
    FROM team_scores
    GROUP BY assigned_team
)
SELECT
    assigned_team,
    ticket_count,
    resolved_tickets,
    avg_resolution_hours,
    sla_met_pct,
    first_contact_resolution_pct,
    avg_csat,
    reopened_count,
    RANK() OVER (ORDER BY avg_resolution_hours ASC) AS resolution_rank
FROM aggregated
ORDER BY resolution_rank, assigned_team;
"""


DELIVERY_EXCEPTIONS_SQL = """
SELECT
    d.region,
    d.status,
    COALESCE(d.delay_reason, 'None') AS delay_reason,
    COUNT(*) AS delivery_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY d.region), 1) AS region_status_pct,
    COUNT(t.ticket_id) AS linked_support_tickets
FROM deliveries d
LEFT JOIN support_tickets t
    ON d.ticket_id = t.ticket_id
WHERE d.status IN ('Failed', 'Rescheduled', 'Cancelled')
GROUP BY d.region, d.status, COALESCE(d.delay_reason, 'None')
ORDER BY delivery_count DESC, d.region;
"""


BACKLOG_BY_SEVERITY_SQL = """
SELECT
    severity,
    status,
    COUNT(*) AS ticket_count,
    ROUND(AVG((julianday(CURRENT_TIMESTAMP) - julianday(created_at)) * 24.0), 2) AS avg_age_hours
FROM support_tickets
WHERE status IN ('Open', 'Escalated')
GROUP BY severity, status
ORDER BY severity, status;
"""


def run_reports(db_path: Path, reports_dir: Path) -> dict[str, Any]:
    reports_dir.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        summary = _fetch_one(conn, EXECUTIVE_SUMMARY_SQL)
        daily = _fetch_all(conn, DAILY_SERVICE_METRICS_SQL)
        team = _fetch_all(conn, TEAM_PERFORMANCE_SQL)
        exceptions = _fetch_all(conn, DELIVERY_EXCEPTIONS_SQL)
        backlog = _fetch_all(conn, BACKLOG_BY_SEVERITY_SQL)

    _write_csv(reports_dir / "daily_service_metrics.csv", daily)
    _write_csv(reports_dir / "team_performance.csv", team)
    _write_csv(reports_dir / "delivery_exceptions.csv", exceptions)
    _write_csv(reports_dir / "backlog_by_severity.csv", backlog)
    (reports_dir / "metrics_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    return {
        "summary": summary,
        "daily": daily,
        "team": team,
        "exceptions": exceptions,
        "backlog": backlog,
    }


def _fetch_one(conn: sqlite3.Connection, sql: str) -> dict[str, Any]:
    row = conn.execute(sql).fetchone()
    return dict(row) if row else {}


def _fetch_all(conn: sqlite3.Connection, sql: str) -> list[dict[str, Any]]:
    return [dict(row) for row in conn.execute(sql).fetchall()]


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
