from __future__ import annotations

import argparse
import json
from pathlib import Path

from serviceops_insight.analytics import run_reports
from serviceops_insight.config import PROJECT_ROOT
from serviceops_insight.dashboard import build_dashboard
from serviceops_insight.etl import (
    generate_raw_data,
    load_warehouse,
    run_pipeline,
    validate_and_report,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the LastMile Service Intelligence pipeline.")
    parser.add_argument(
        "command",
        nargs="?",
        default="all",
        choices=["all", "generate", "load", "analyze"],
        help="Pipeline step to run.",
    )
    parser.add_argument("--base-dir", type=Path, default=PROJECT_ROOT, help="Project root directory.")
    parser.add_argument("--tickets", type=int, default=260, help="Number of support ticket rows to generate.")
    parser.add_argument("--deliveries", type=int, default=210, help="Number of delivery rows to generate.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for deterministic sample data.")
    args = parser.parse_args(argv)

    if args.command == "all":
        result = run_pipeline(args.base_dir, ticket_rows=args.tickets, delivery_rows=args.deliveries, seed=args.seed)
        _print_result(result)
        return 0

    if args.command == "generate":
        result = generate_raw_data(args.base_dir, ticket_rows=args.tickets, delivery_rows=args.deliveries, seed=args.seed)
        _print_result(result)
        return 0

    if args.command == "load":
        quality_report = validate_and_report(args.base_dir)
        if not quality_report["passed"]:
            print(json.dumps(quality_report, indent=2))
            return 1
        db_path = load_warehouse(args.base_dir)
        _print_result({"db_path": db_path})
        return 0

    if args.command == "analyze":
        reports_dir = args.base_dir / "reports"
        db_path = args.base_dir / "data" / "warehouse" / "serviceops.db"
        report_data = run_reports(db_path, reports_dir)
        quality_path = reports_dir / "data_quality_report.json"
        quality_report = json.loads(quality_path.read_text(encoding="utf-8")) if quality_path.exists() else {"passed": True, "total_errors": 0}
        dashboard_path = build_dashboard(report_data, quality_report, reports_dir / "dashboard.html")
        _print_result({"reports_dir": reports_dir, "dashboard_path": dashboard_path})
        return 0

    return 1


def _print_result(result: dict[str, object]) -> None:
    printable = {key: str(value) for key, value in result.items()}
    print(json.dumps(printable, indent=2))


if __name__ == "__main__":
    raise SystemExit(main())

