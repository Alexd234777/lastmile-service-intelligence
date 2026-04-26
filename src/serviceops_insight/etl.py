from __future__ import annotations

import csv
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from serviceops_insight.analytics import run_reports
from serviceops_insight.config import PROJECT_ROOT, SQL_DIR
from serviceops_insight.dashboard import build_dashboard
from serviceops_insight.data_generator import generate_seed_data
from serviceops_insight.quality import validate_raw_files, write_quality_report


def run_pipeline(
    base_dir: Path = PROJECT_ROOT,
    ticket_rows: int = 260,
    delivery_rows: int = 210,
    seed: int = 42,
) -> dict[str, Any]:
    paths = _paths(base_dir)
    generated = generate_raw_data(base_dir, ticket_rows, delivery_rows, seed)
    quality_report = validate_and_report(base_dir)
    if not quality_report["passed"]:
        raise ValueError(f"Data quality failed with {quality_report['total_errors']} error(s)")

    db_path = load_warehouse(base_dir)
    report_data = run_reports(db_path, paths["reports"])
    dashboard_path = build_dashboard(report_data, quality_report, paths["reports"] / "dashboard.html")

    return {
        "generated": generated,
        "quality_report": paths["reports"] / "data_quality_report.json",
        "db_path": db_path,
        "reports_dir": paths["reports"],
        "dashboard_path": dashboard_path,
    }


def generate_raw_data(
    base_dir: Path = PROJECT_ROOT,
    ticket_rows: int = 260,
    delivery_rows: int = 210,
    seed: int = 42,
) -> dict[str, Path]:
    paths = _paths(base_dir)
    return generate_seed_data(paths["raw"], ticket_rows=ticket_rows, delivery_rows=delivery_rows, seed=seed)


def validate_and_report(base_dir: Path = PROJECT_ROOT) -> dict[str, object]:
    paths = _paths(base_dir)
    results = validate_raw_files(paths["raw"])
    return write_quality_report(results, paths["reports"] / "data_quality_report.json")


def load_warehouse(base_dir: Path = PROJECT_ROOT) -> Path:
    paths = _paths(base_dir)
    paths["warehouse"].mkdir(parents=True, exist_ok=True)
    db_path = paths["warehouse"] / "serviceops.db"
    schema_path = paths["sql"] / "warehouse_schema.sql"
    if not schema_path.exists():
        schema_path = SQL_DIR / "warehouse_schema.sql"

    with closing(sqlite3.connect(db_path)) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(schema_path.read_text(encoding="utf-8"))
        _clear_tables(conn)
        run_id = str(uuid.uuid4())
        _load_support_tickets(conn, paths["raw"] / "support_tickets.csv")
        _audit(conn, run_id, "load_support_tickets", "success", _table_count(conn, "support_tickets"))
        _load_deliveries(conn, paths["raw"] / "deliveries.csv")
        _audit(conn, run_id, "load_deliveries", "success", _table_count(conn, "deliveries"))
        conn.commit()

    return db_path


def _paths(base_dir: Path) -> dict[str, Path]:
    return {
        "base": base_dir,
        "raw": base_dir / "data" / "raw",
        "warehouse": base_dir / "data" / "warehouse",
        "reports": base_dir / "reports",
        "sql": base_dir / "sql",
    }


def _clear_tables(conn: sqlite3.Connection) -> None:
    conn.execute("DELETE FROM etl_audit")
    conn.execute("DELETE FROM deliveries")
    conn.execute("DELETE FROM support_tickets")


def _load_support_tickets(conn: sqlite3.Connection, path: Path) -> None:
    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        conn.executemany(
            """
            INSERT INTO support_tickets (
                ticket_id, created_at, resolved_at, channel, category, severity, status,
                assigned_team, reopen_count, first_contact_resolved, customer_region,
                satisfaction_score, queue_wait_seconds
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                (
                    row["ticket_id"],
                    row["created_at"],
                    _blank_to_none(row["resolved_at"]),
                    row["channel"],
                    row["category"],
                    row["severity"],
                    row["status"],
                    row["assigned_team"],
                    int(row["reopen_count"]),
                    int(row["first_contact_resolved"]),
                    row["customer_region"],
                    _float_or_none(row["satisfaction_score"]),
                    int(row["queue_wait_seconds"]),
                )
                for row in reader
            ),
        )


def _load_deliveries(conn: sqlite3.Connection, path: Path) -> None:
    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        conn.executemany(
            """
            INSERT INTO deliveries (
                delivery_id, scheduled_date, promised_window_start, promised_window_end,
                completed_at, region, service_type, status, appliance_category, technician_id,
                ticket_id, delay_reason
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                (
                    row["delivery_id"],
                    row["scheduled_date"],
                    row["promised_window_start"],
                    row["promised_window_end"],
                    _blank_to_none(row["completed_at"]),
                    row["region"],
                    row["service_type"],
                    row["status"],
                    row["appliance_category"],
                    row["technician_id"],
                    _blank_to_none(row["ticket_id"]),
                    _blank_to_none(row["delay_reason"]),
                )
                for row in reader
            ),
        )


def _audit(
    conn: sqlite3.Connection,
    run_id: str,
    step_name: str,
    status: str,
    row_count: int,
    detail: str = "",
) -> None:
    conn.execute(
        """
        INSERT INTO etl_audit (run_id, step_name, status, row_count, detail, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (run_id, step_name, status, row_count, detail, datetime.now(timezone.utc).isoformat()),
    )


def _table_count(conn: sqlite3.Connection, table_name: str) -> int:
    cursor = conn.execute(f"SELECT COUNT(*) FROM {table_name}")
    return int(cursor.fetchone()[0])


def _blank_to_none(value: str) -> str | None:
    value = value.strip()
    return value or None


def _float_or_none(value: str) -> float | None:
    value = value.strip()
    return float(value) if value else None
