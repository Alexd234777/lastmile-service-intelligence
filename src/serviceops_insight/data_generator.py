from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path


CHANNELS = ["Phone", "Chat", "Email", "Mobile App", "Store Escalation"]
CATEGORIES = [
    "Delivery Reschedule",
    "Appliance Installation",
    "Damaged Item",
    "Order Status",
    "Technician App Support",
    "Warranty Question",
]
SEVERITIES = ["P1", "P2", "P3", "P4"]
STATUS_VALUES = ["Resolved", "Closed", "Open", "Escalated"]
TEAMS = [
    "Customer Care",
    "Dispatch Support",
    "Field Operations",
    "Technology Support",
    "Appliance Resolution",
]
REGIONS = ["Central", "Midwest", "Northeast", "Southeast", "Southwest", "West"]
APPLIANCES = ["Washer", "Dryer", "Refrigerator", "Range", "Dishwasher", "Microwave"]
DELIVERY_STATUSES = ["Delivered", "Rescheduled", "Failed", "Cancelled"]
DELAY_REASONS = [
    "",
    "Customer unavailable",
    "Inventory mismatch",
    "Route capacity",
    "Technician app issue",
    "Address validation",
]
SERVICE_TYPES = ["Delivery Only", "Delivery and Install", "Install Follow-up"]


def generate_seed_data(
    raw_dir: Path,
    ticket_rows: int = 260,
    delivery_rows: int = 210,
    seed: int = 42,
) -> dict[str, Path]:
    """Generate deterministic CSV files for a local analytics warehouse."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    anchor = datetime(2026, 4, 1, 8, 0, 0)

    tickets_path = raw_dir / "support_tickets.csv"
    deliveries_path = raw_dir / "deliveries.csv"
    ticket_ids = _write_support_tickets(tickets_path, ticket_rows, rng, anchor)
    _write_deliveries(deliveries_path, delivery_rows, ticket_ids, rng, anchor)

    return {"support_tickets": tickets_path, "deliveries": deliveries_path}


def _write_support_tickets(
    path: Path,
    rows: int,
    rng: random.Random,
    anchor: datetime,
) -> list[str]:
    ticket_ids: list[str] = []
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "ticket_id",
                "created_at",
                "resolved_at",
                "channel",
                "category",
                "severity",
                "status",
                "assigned_team",
                "reopen_count",
                "first_contact_resolved",
                "customer_region",
                "satisfaction_score",
                "queue_wait_seconds",
            ],
        )
        writer.writeheader()
        for index in range(rows):
            ticket_id = f"TCK-{100001 + index}"
            ticket_ids.append(ticket_id)
            severity = rng.choices(SEVERITIES, weights=[8, 18, 44, 30], k=1)[0]
            status = rng.choices(STATUS_VALUES, weights=[60, 18, 14, 8], k=1)[0]
            created_at = anchor - timedelta(
                days=rng.randint(0, 59),
                hours=rng.randint(0, 12),
                minutes=rng.choice([0, 5, 10, 15, 20, 30, 45]),
            )
            resolved_at = ""
            resolution_hours = _resolution_hours(severity, rng)
            if status in {"Resolved", "Closed"}:
                resolved_at = _format_dt(created_at + timedelta(hours=resolution_hours))

            queue_wait = rng.randint(30, 780)
            first_contact_resolved = int(status in {"Resolved", "Closed"} and rng.random() > 0.42)
            satisfaction = ""
            if status in {"Resolved", "Closed"}:
                base_score = 4.4 if first_contact_resolved else 3.7
                severity_penalty = {"P1": 0.55, "P2": 0.25, "P3": 0.05, "P4": 0.0}[severity]
                satisfaction = round(max(1.0, min(5.0, base_score - severity_penalty + rng.uniform(-0.5, 0.4))), 1)

            writer.writerow(
                {
                    "ticket_id": ticket_id,
                    "created_at": _format_dt(created_at),
                    "resolved_at": resolved_at,
                    "channel": rng.choice(CHANNELS),
                    "category": rng.choice(CATEGORIES),
                    "severity": severity,
                    "status": status,
                    "assigned_team": rng.choice(TEAMS),
                    "reopen_count": rng.choices([0, 1, 2, 3], weights=[78, 16, 5, 1], k=1)[0],
                    "first_contact_resolved": first_contact_resolved,
                    "customer_region": rng.choice(REGIONS),
                    "satisfaction_score": satisfaction,
                    "queue_wait_seconds": queue_wait,
                }
            )
    return ticket_ids


def _write_deliveries(
    path: Path,
    rows: int,
    ticket_ids: list[str],
    rng: random.Random,
    anchor: datetime,
) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "delivery_id",
                "scheduled_date",
                "promised_window_start",
                "promised_window_end",
                "completed_at",
                "region",
                "service_type",
                "status",
                "appliance_category",
                "technician_id",
                "ticket_id",
                "delay_reason",
            ],
        )
        writer.writeheader()
        for index in range(rows):
            status = rng.choices(DELIVERY_STATUSES, weights=[72, 15, 9, 4], k=1)[0]
            scheduled_date = (anchor - timedelta(days=rng.randint(0, 59))).date()
            window_start_hour = rng.choice([8, 10, 12, 14, 16])
            window_start = datetime.combine(scheduled_date, datetime.min.time()) + timedelta(hours=window_start_hour)
            window_end = window_start + timedelta(hours=2)
            completed_at = ""
            if status == "Delivered":
                completed_at = _format_dt(window_start + timedelta(minutes=rng.randint(15, 155)))

            linked_ticket = ""
            delay_reason = ""
            if status in {"Rescheduled", "Failed", "Cancelled"} or rng.random() < 0.28:
                linked_ticket = rng.choice(ticket_ids)
            if status in {"Rescheduled", "Failed"}:
                delay_reason = rng.choice([reason for reason in DELAY_REASONS if reason])

            writer.writerow(
                {
                    "delivery_id": f"DLV-{300001 + index}",
                    "scheduled_date": scheduled_date.isoformat(),
                    "promised_window_start": _format_dt(window_start),
                    "promised_window_end": _format_dt(window_end),
                    "completed_at": completed_at,
                    "region": rng.choice(REGIONS),
                    "service_type": rng.choice(SERVICE_TYPES),
                    "status": status,
                    "appliance_category": rng.choice(APPLIANCES),
                    "technician_id": f"TECH-{rng.randint(101, 145)}",
                    "ticket_id": linked_ticket,
                    "delay_reason": delay_reason,
                }
            )


def _resolution_hours(severity: str, rng: random.Random) -> float:
    ranges = {
        "P1": (1, 12),
        "P2": (3, 30),
        "P3": (8, 72),
        "P4": (12, 120),
    }
    low, high = ranges[severity]
    return rng.uniform(low, high)


def _format_dt(value: datetime) -> str:
    return value.replace(microsecond=0).isoformat(sep=" ")

