CREATE TABLE IF NOT EXISTS support_tickets (
    ticket_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    resolved_at TEXT,
    channel TEXT NOT NULL,
    category TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('P1', 'P2', 'P3', 'P4')),
    status TEXT NOT NULL CHECK (status IN ('Resolved', 'Closed', 'Open', 'Escalated')),
    assigned_team TEXT NOT NULL,
    reopen_count INTEGER NOT NULL DEFAULT 0,
    first_contact_resolved INTEGER NOT NULL CHECK (first_contact_resolved IN (0, 1)),
    customer_region TEXT NOT NULL,
    satisfaction_score REAL,
    queue_wait_seconds INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS deliveries (
    delivery_id TEXT PRIMARY KEY,
    scheduled_date TEXT NOT NULL,
    promised_window_start TEXT NOT NULL,
    promised_window_end TEXT NOT NULL,
    completed_at TEXT,
    region TEXT NOT NULL,
    service_type TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('Delivered', 'Rescheduled', 'Failed', 'Cancelled')),
    appliance_category TEXT NOT NULL,
    technician_id TEXT NOT NULL,
    ticket_id TEXT,
    delay_reason TEXT,
    FOREIGN KEY (ticket_id) REFERENCES support_tickets(ticket_id)
);

CREATE TABLE IF NOT EXISTS etl_audit (
    audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    step_name TEXT NOT NULL,
    status TEXT NOT NULL,
    row_count INTEGER NOT NULL,
    detail TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_support_tickets_created_at ON support_tickets(created_at);
CREATE INDEX IF NOT EXISTS idx_support_tickets_status ON support_tickets(status);
CREATE INDEX IF NOT EXISTS idx_support_tickets_severity ON support_tickets(severity);
CREATE INDEX IF NOT EXISTS idx_deliveries_status ON deliveries(status);
CREATE INDEX IF NOT EXISTS idx_deliveries_ticket_id ON deliveries(ticket_id);

