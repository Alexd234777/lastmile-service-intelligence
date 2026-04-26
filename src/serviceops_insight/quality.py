from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path


SUPPORT_SEVERITIES = {"P1", "P2", "P3", "P4"}
SUPPORT_STATUSES = {"Resolved", "Closed", "Open", "Escalated"}
DELIVERY_STATUSES = {"Delivered", "Rescheduled", "Failed", "Cancelled"}


@dataclass
class QualityResult:
    dataset: str
    rows_checked: int
    errors: list[str]

    @property
    def passed(self) -> bool:
        return not self.errors


def validate_raw_files(raw_dir: Path) -> list[QualityResult]:
    support_path = raw_dir / "support_tickets.csv"
    delivery_path = raw_dir / "deliveries.csv"
    support_result = validate_support_tickets(support_path)
    known_tickets = _read_ticket_ids(support_path) if support_result.passed else set()
    delivery_result = validate_deliveries(delivery_path, known_tickets)
    return [support_result, delivery_result]


def write_quality_report(results: list[QualityResult], output_path: Path) -> dict[str, object]:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    report = {
        "passed": all(result.passed for result in results),
        "total_errors": sum(len(result.errors) for result in results),
        "datasets": [asdict(result) | {"passed": result.passed} for result in results],
    }
    output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def validate_support_tickets(path: Path) -> QualityResult:
    errors: list[str] = []
    seen_ids: set[str] = set()
    rows_checked = 0

    if not path.exists():
        return QualityResult("support_tickets", 0, [f"Missing file: {path}"])

    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for line_number, row in enumerate(reader, start=2):
            rows_checked += 1
            ticket_id = row.get("ticket_id", "").strip()
            if not ticket_id:
                errors.append(f"line {line_number}: ticket_id is required")
            elif ticket_id in seen_ids:
                errors.append(f"line {line_number}: duplicate ticket_id {ticket_id}")
            seen_ids.add(ticket_id)

            _require_datetime(row, "created_at", line_number, errors)
            resolved = row.get("resolved_at", "").strip()
            if resolved:
                _require_datetime(row, "resolved_at", line_number, errors)
                created_dt = _parse_dt(row.get("created_at", ""))
                resolved_dt = _parse_dt(resolved)
                if created_dt and resolved_dt and resolved_dt < created_dt:
                    errors.append(f"line {line_number}: resolved_at precedes created_at")

            _require_allowed(row, "severity", SUPPORT_SEVERITIES, line_number, errors)
            _require_allowed(row, "status", SUPPORT_STATUSES, line_number, errors)
            _require_int(row, "reopen_count", line_number, errors, minimum=0)
            _require_int(row, "first_contact_resolved", line_number, errors, allowed={0, 1})
            _require_int(row, "queue_wait_seconds", line_number, errors, minimum=0)
            satisfaction = row.get("satisfaction_score", "").strip()
            if satisfaction:
                _require_float(row, "satisfaction_score", line_number, errors, minimum=1.0, maximum=5.0)

    return QualityResult("support_tickets", rows_checked, errors)


def validate_deliveries(path: Path, known_ticket_ids: set[str]) -> QualityResult:
    errors: list[str] = []
    seen_ids: set[str] = set()
    rows_checked = 0

    if not path.exists():
        return QualityResult("deliveries", 0, [f"Missing file: {path}"])

    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for line_number, row in enumerate(reader, start=2):
            rows_checked += 1
            delivery_id = row.get("delivery_id", "").strip()
            if not delivery_id:
                errors.append(f"line {line_number}: delivery_id is required")
            elif delivery_id in seen_ids:
                errors.append(f"line {line_number}: duplicate delivery_id {delivery_id}")
            seen_ids.add(delivery_id)

            _require_datetime(row, "promised_window_start", line_number, errors)
            _require_datetime(row, "promised_window_end", line_number, errors)
            completed = row.get("completed_at", "").strip()
            if completed:
                _require_datetime(row, "completed_at", line_number, errors)
            _require_allowed(row, "status", DELIVERY_STATUSES, line_number, errors)

            linked_ticket = row.get("ticket_id", "").strip()
            if linked_ticket and known_ticket_ids and linked_ticket not in known_ticket_ids:
                errors.append(f"line {line_number}: unknown linked ticket_id {linked_ticket}")

    return QualityResult("deliveries", rows_checked, errors)


def _read_ticket_ids(path: Path) -> set[str]:
    with path.open(newline="", encoding="utf-8") as file:
        return {row["ticket_id"].strip() for row in csv.DictReader(file) if row.get("ticket_id")}


def _require_datetime(row: dict[str, str], field: str, line_number: int, errors: list[str]) -> None:
    value = row.get(field, "").strip()
    if not value:
        errors.append(f"line {line_number}: {field} is required")
        return
    if not _parse_dt(value):
        errors.append(f"line {line_number}: {field} must be ISO datetime")


def _require_allowed(
    row: dict[str, str],
    field: str,
    allowed: set[str],
    line_number: int,
    errors: list[str],
) -> None:
    value = row.get(field, "").strip()
    if value not in allowed:
        errors.append(f"line {line_number}: {field} value {value!r} is not allowed")


def _require_int(
    row: dict[str, str],
    field: str,
    line_number: int,
    errors: list[str],
    minimum: int | None = None,
    allowed: set[int] | None = None,
) -> None:
    value = row.get(field, "").strip()
    try:
        parsed = int(value)
    except ValueError:
        errors.append(f"line {line_number}: {field} must be an integer")
        return

    if minimum is not None and parsed < minimum:
        errors.append(f"line {line_number}: {field} must be at least {minimum}")
    if allowed is not None and parsed not in allowed:
        errors.append(f"line {line_number}: {field} must be one of {sorted(allowed)}")


def _require_float(
    row: dict[str, str],
    field: str,
    line_number: int,
    errors: list[str],
    minimum: float,
    maximum: float,
) -> None:
    value = row.get(field, "").strip()
    try:
        parsed = float(value)
    except ValueError:
        errors.append(f"line {line_number}: {field} must be numeric")
        return
    if parsed < minimum or parsed > maximum:
        errors.append(f"line {line_number}: {field} must be between {minimum} and {maximum}")


def _parse_dt(value: str) -> datetime | None:
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None

