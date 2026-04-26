-- SQL portfolio reference.
-- Runtime queries live in src/serviceops_insight/analytics.py so tests can exercise them.
-- These are written in SQLite syntax and translate directly to T-SQL with DATE/JULIANDAY changes.

-- Daily service metrics with SLA scoring.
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

-- Team performance with a window-function rank.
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

-- Delivery exception analysis joined to support activity.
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

