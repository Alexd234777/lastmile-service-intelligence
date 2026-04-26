from __future__ import annotations

import sqlite3
import sys
import unittest
import shutil
import uuid
from contextlib import closing
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from serviceops_insight.etl import run_pipeline


class PipelineTest(unittest.TestCase):
    def test_pipeline_generates_warehouse_reports_and_dashboard(self) -> None:
        temp_root = ROOT / ".tmp"
        temp_root.mkdir(exist_ok=True)
        temp_dir = temp_root / f"pipeline-{uuid.uuid4().hex}"
        temp_dir.mkdir()
        try:
            result = run_pipeline(temp_dir, ticket_rows=48, delivery_rows=40, seed=7)

            self.assertTrue(result["db_path"].exists())
            self.assertTrue(result["dashboard_path"].exists())
            self.assertTrue((result["reports_dir"] / "daily_service_metrics.csv").exists())
            self.assertTrue((result["reports_dir"] / "team_performance.csv").exists())
            self.assertTrue((result["reports_dir"] / "data_quality_report.json").exists())

            with closing(sqlite3.connect(result["db_path"])) as conn:
                ticket_count = conn.execute("SELECT COUNT(*) FROM support_tickets").fetchone()[0]
                delivery_count = conn.execute("SELECT COUNT(*) FROM deliveries").fetchone()[0]
                audit_count = conn.execute("SELECT COUNT(*) FROM etl_audit").fetchone()[0]

            self.assertEqual(ticket_count, 48)
            self.assertEqual(delivery_count, 40)
            self.assertEqual(audit_count, 2)

            dashboard = result["dashboard_path"].read_text(encoding="utf-8")
            self.assertIn("LastMile Service Intelligence", dashboard)
            self.assertIn("Team Performance", dashboard)
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
