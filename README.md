# LastMile Service Intelligence

A compact software engineering and data analytics project for last-mile delivery support operations. The project mirrors the kind of work described in the Home Depot / Temco Logistics software engineer posting: Python data movement, SQL analytics, ETL troubleshooting, BI-ready reporting, iterative delivery, and operational documentation.

![Dashboard preview](docs/images/dashboard-preview.png)

## What It Does

- Generates realistic support ticket and appliance delivery data.
- Validates raw CSV data with repeatable data quality checks.
- Loads a local SQLite warehouse using a documented schema.
- Runs SQL analytics with CTEs, joins, CASE logic, and window functions.
- Exports BI-ready CSV extracts for Tableau, SSRS, Power BI, or BigQuery-style workflows.
- Builds a responsive HTML dashboard for support, delivery, SLA, and contact center metrics.
- Includes a runbook, data dictionary, agile board, and resume notes.

SQLite is used so the project runs anywhere. The SQL and documentation are written to translate cleanly to Microsoft SQL Server / T-SQL environments.

## Architecture

![Pipeline architecture](docs/images/pipeline-architecture.png)

## Quick Start

From the project root:

```powershell
$env:PYTHONPATH = "src"
python -m serviceops_insight.cli all
```

Run tests:

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests
```

Open the generated dashboard:

```text
reports/dashboard.html
```

## Project Structure

```text
src/serviceops_insight/     Python ETL, validation, analytics, dashboard code
sql/                        Warehouse schema and analytics SQL
docs/                       Runbook, data dictionary, agile board, resume notes
tests/                      Pipeline regression tests
data/raw/                   Generated CSV input files
data/warehouse/             Generated SQLite warehouse
reports/                    Generated BI extracts and dashboard
```

## Portfolio Pitch

This project demonstrates an entry-level software engineer who can build and maintain data-driven production workflows: create data pipelines, debug SQL, document complex processes, collaborate through issue-style planning, and deliver operational metrics that customer support and logistics teams can use.

## Resume Bullet Draft

- Built a Python ETL and SQL analytics pipeline for last-mile delivery support operations, generating validated raw data, loading a local warehouse, and exporting BI-ready SLA, contact center, and delivery exception metrics.
- Designed SQL reporting queries with CTEs, joins, CASE-based SLA rules, and window functions to track resolution time, first contact resolution, customer satisfaction, backlog, and team performance.
- Created production-style documentation including a runbook, data dictionary, agile/JIRA-style board, and troubleshooting notes to support maintainability and handoff.
