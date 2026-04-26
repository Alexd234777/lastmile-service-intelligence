# Runbook

## Purpose

This runbook documents how to operate and troubleshoot the LastMile Service Intelligence pipeline.

## Standard Run

```powershell
$env:PYTHONPATH = "src"
python -m serviceops_insight.cli all
```

Expected outputs:

- `data/raw/support_tickets.csv`
- `data/raw/deliveries.csv`
- `data/warehouse/serviceops.db`
- `reports/data_quality_report.json`
- `reports/metrics_summary.json`
- `reports/daily_service_metrics.csv`
- `reports/team_performance.csv`
- `reports/delivery_exceptions.csv`
- `reports/backlog_by_severity.csv`
- `reports/dashboard.html`

## Validation Failure

If the pipeline fails during validation:

1. Open `reports/data_quality_report.json`.
2. Review the dataset and line number in the error list.
3. Correct the raw CSV file or regenerate deterministic sample data.
4. Re-run the pipeline.

Common causes:

- Missing ticket or delivery identifiers.
- Unknown severity, status, or delivery status.
- Invalid datetime values.
- Linked delivery ticket that does not exist in `support_tickets`.

## Warehouse Troubleshooting

If loading fails:

1. Confirm `sql/warehouse_schema.sql` exists.
2. Confirm data quality checks passed.
3. Delete the generated `data/warehouse/serviceops.db` file and re-run the pipeline.
4. Inspect `etl_audit` for the last successful step.

## Production Monitoring Notes

In a production environment, add:

- Scheduled execution through CI, Airflow, Dataform, SQL Server Agent, or Cloud Scheduler.
- Alerting when validation fails or row counts differ from expected thresholds.
- Runtime logging with run IDs and source file checksums.
- Dashboard refresh checks for Tableau, SSRS, or Power BI extracts.

