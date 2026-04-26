# Agile Board

This document is a lightweight JIRA-style board that shows iterative delivery discipline.

## Done

| Key | Story | Acceptance Criteria |
| --- | --- | --- |
| LSI-1 | Generate representative support and delivery data. | Deterministic CSV files are created with support tickets, delivery records, exception reasons, teams, and regions. |
| LSI-2 | Validate raw files before warehouse loading. | Required fields, allowed values, timestamps, duplicates, and linked ticket IDs are checked. |
| LSI-3 | Build SQL warehouse schema. | Tables, primary keys, foreign keys, and indexes are defined in `sql/warehouse_schema.sql`. |
| LSI-4 | Produce BI-ready metrics. | CSV extracts are generated for daily service, team performance, delivery exceptions, and backlog. |
| LSI-5 | Create executive dashboard. | `reports/dashboard.html` displays KPI cards, SLA trend, team performance, exceptions, and backlog. |
| LSI-6 | Document operational handoff. | Runbook, data dictionary, resume notes, and test workflow are included. |

## Backlog Enhancements

| Key | Story | Value |
| --- | --- | --- |
| LSI-7 | Add SQL Server deployment script. | Demonstrates Microsoft SQL Server / T-SQL readiness. |
| LSI-8 | Add BigQuery-compatible SQL model. | Demonstrates cloud warehouse transferability. |
| LSI-9 | Publish Tableau workbook mockup or screenshots. | Strengthens BI platform alignment. |
| LSI-10 | Add CI workflow. | Shows automated test and quality gate discipline. |

