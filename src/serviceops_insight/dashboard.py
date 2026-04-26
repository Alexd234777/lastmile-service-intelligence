from __future__ import annotations

import html
from pathlib import Path
from typing import Any


def build_dashboard(
    report_data: dict[str, Any],
    quality_report: dict[str, object],
    output_path: Path,
) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary = report_data["summary"]
    daily = report_data["daily"]
    team = report_data["team"]
    exceptions = report_data["exceptions"]
    backlog = report_data["backlog"]

    output_path.write_text(
        _render_page(summary, daily, team, exceptions, backlog, quality_report),
        encoding="utf-8",
    )
    return output_path


def _render_page(
    summary: dict[str, Any],
    daily: list[dict[str, Any]],
    team: list[dict[str, Any]],
    exceptions: list[dict[str, Any]],
    backlog: list[dict[str, Any]],
    quality_report: dict[str, object],
) -> str:
    quality_state = "Passed" if quality_report.get("passed") else "Failed"
    quality_tone = "good" if quality_report.get("passed") else "risk"
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>LastMile Service Intelligence</title>
  <style>
    :root {{
      --ink: #17212b;
      --muted: #667085;
      --line: #d8dee8;
      --surface: #ffffff;
      --page: #f5f7fa;
      --orange: #f96302;
      --blue: #2563eb;
      --green: #16803c;
      --red: #b42318;
      --amber: #b54708;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--page);
      color: var(--ink);
      font-family: Arial, Helvetica, sans-serif;
      letter-spacing: 0;
    }}
    header {{
      background: #1f2933;
      color: white;
      padding: 28px clamp(20px, 5vw, 64px);
      border-bottom: 5px solid var(--orange);
    }}
    h1, h2, h3, p {{ margin-top: 0; }}
    h1 {{ margin-bottom: 8px; font-size: 32px; line-height: 1.15; }}
    header p {{ margin: 0; max-width: 960px; color: #d7dde6; line-height: 1.5; }}
    main {{ padding: 28px clamp(20px, 5vw, 64px) 48px; }}
    section {{ margin-bottom: 28px; }}
    .section-title {{ display: flex; justify-content: space-between; gap: 16px; align-items: end; }}
    .section-title p {{ color: var(--muted); margin-bottom: 0; }}
    .metric-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 14px;
    }}
    .metric-card {{
      min-height: 128px;
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 18px;
    }}
    .metric-label {{ color: var(--muted); font-size: 13px; margin-bottom: 10px; }}
    .metric-value {{ font-size: 28px; font-weight: 700; line-height: 1.15; }}
    .metric-caption {{ color: var(--muted); font-size: 13px; margin-top: 8px; line-height: 1.35; }}
    .good .metric-value {{ color: var(--green); }}
    .risk .metric-value {{ color: var(--red); }}
    .focus .metric-value {{ color: var(--blue); }}
    .chart, .table-wrap {{
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 18px;
      overflow-x: auto;
    }}
    .chart svg {{ width: 100%; min-width: 680px; height: 240px; display: block; }}
    table {{ width: 100%; border-collapse: collapse; min-width: 760px; }}
    th, td {{ padding: 11px 12px; border-bottom: 1px solid var(--line); text-align: left; font-size: 14px; }}
    th {{ color: var(--muted); font-size: 12px; text-transform: uppercase; }}
    .pill {{
      display: inline-block;
      min-width: 86px;
      text-align: center;
      padding: 5px 8px;
      border-radius: 999px;
      background: #edf2ff;
      color: var(--blue);
      font-size: 12px;
      font-weight: 700;
    }}
    .pill.risk {{ background: #fff1f0; color: var(--red); }}
    .pill.good {{ background: #eaf7ef; color: var(--green); }}
    footer {{ color: var(--muted); font-size: 13px; padding-top: 10px; }}
    @media (max-width: 640px) {{
      h1 {{ font-size: 26px; }}
      .section-title {{ display: block; }}
      .metric-value {{ font-size: 24px; }}
    }}
  </style>
</head>
<body>
  <header>
    <h1>LastMile Service Intelligence</h1>
    <p>Operational ETL and BI dashboard for delivery support, contact center, and service management metrics.</p>
  </header>
  <main>
    <section>
      <div class="metric-grid">
        {_metric_card("Tickets Opened", summary.get("tickets_opened"), "Generated support volume", "focus")}
        {_metric_card("SLA Met", _percent(summary.get("sla_met_pct")), "Resolved tickets inside severity SLA", "good")}
        {_metric_card("First Contact Resolution", _percent(summary.get("first_contact_resolution_pct")), "Contact center quality signal", "good")}
        {_metric_card("Avg Queue Wait", f"{summary.get('avg_queue_wait_minutes', 0)} min", "Average speed to answer proxy", "")}
        {_metric_card("Delivery Exceptions", summary.get("delivery_exceptions"), "Failed, rescheduled, or cancelled", "risk")}
        {_metric_card("Data Quality", quality_state, f"{quality_report.get('total_errors', 0)} validation errors", quality_tone)}
      </div>
    </section>

    <section>
      <div class="section-title">
        <div>
          <h2>Daily SLA Trend</h2>
          <p>BI-ready metrics generated from the SQL warehouse.</p>
        </div>
      </div>
      <div class="chart">{_line_chart(daily)}</div>
    </section>

    <section>
      <div class="section-title">
        <div>
          <h2>Team Performance</h2>
          <p>Resolution time, SLA, FCR, CSAT, and reopen indicators by support team.</p>
        </div>
      </div>
      <div class="table-wrap">{_team_table(team)}</div>
    </section>

    <section>
      <div class="section-title">
        <div>
          <h2>Delivery Exceptions</h2>
          <p>Exceptions grouped by region, status, and delay reason.</p>
        </div>
      </div>
      <div class="table-wrap">{_exception_table(exceptions)}</div>
    </section>

    <section>
      <div class="section-title">
        <div>
          <h2>Open Backlog</h2>
          <p>Current unresolved work by priority and status.</p>
        </div>
      </div>
      <div class="table-wrap">{_backlog_table(backlog)}</div>
    </section>

    <footer>Generated locally by the Python ETL pipeline. CSV extracts are available in the reports directory.</footer>
  </main>
</body>
</html>
"""


def _metric_card(label: str, value: object, caption: str, tone: str) -> str:
    tone_class = f" {tone}" if tone else ""
    return f"""
        <article class="metric-card{tone_class}">
          <div class="metric-label">{html.escape(label)}</div>
          <div class="metric-value">{html.escape(str(value))}</div>
          <div class="metric-caption">{html.escape(caption)}</div>
        </article>
    """


def _line_chart(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "<p>No daily metrics available.</p>"

    values = [_as_float(row.get("sla_met_pct")) for row in rows]
    labels = [str(row.get("service_date", "")) for row in rows]
    width = 760
    height = 220
    pad_left = 46
    pad_bottom = 34
    pad_top = 20
    plot_width = width - pad_left - 24
    plot_height = height - pad_top - pad_bottom
    min_value = 0
    max_value = 100
    step = plot_width / max(1, len(values) - 1)

    points = []
    circles = []
    for index, value in enumerate(values):
        x = pad_left + index * step
        y = pad_top + plot_height - ((value - min_value) / (max_value - min_value) * plot_height)
        points.append(f"{x:.1f},{y:.1f}")
        if index in {0, len(values) - 1} or index % 8 == 0:
            circles.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.8" fill="#2563eb"></circle>')

    x_labels = []
    for index in [0, len(labels) // 2, len(labels) - 1]:
        x = pad_left + index * step
        x_labels.append(
            f'<text x="{x:.1f}" y="{height - 8}" text-anchor="middle" font-size="11" fill="#667085">{html.escape(labels[index])}</text>'
        )

    return f"""
      <svg viewBox="0 0 {width} {height}" role="img" aria-label="Daily SLA trend chart">
        <line x1="{pad_left}" y1="{pad_top}" x2="{pad_left}" y2="{height - pad_bottom}" stroke="#d8dee8"></line>
        <line x1="{pad_left}" y1="{height - pad_bottom}" x2="{width - 24}" y2="{height - pad_bottom}" stroke="#d8dee8"></line>
        <text x="8" y="{pad_top + 6}" font-size="11" fill="#667085">100%</text>
        <text x="16" y="{height - pad_bottom}" font-size="11" fill="#667085">0%</text>
        <polyline points="{' '.join(points)}" fill="none" stroke="#2563eb" stroke-width="3"></polyline>
        {''.join(circles)}
        {''.join(x_labels)}
      </svg>
    """


def _team_table(rows: list[dict[str, Any]]) -> str:
    table_rows = []
    for row in rows:
        table_rows.append(
            "<tr>"
            f"<td>{html.escape(str(row['assigned_team']))}</td>"
            f"<td>{row['ticket_count']}</td>"
            f"<td>{row['resolved_tickets']}</td>"
            f"<td>{row['avg_resolution_hours']}</td>"
            f"<td><span class=\"pill good\">{_percent(row['sla_met_pct'])}</span></td>"
            f"<td>{_percent(row['first_contact_resolution_pct'])}</td>"
            f"<td>{row['avg_csat']}</td>"
            f"<td>{row['reopened_count']}</td>"
            f"<td>{row['resolution_rank']}</td>"
            "</tr>"
        )
    return f"""
      <table>
        <thead>
          <tr>
            <th>Team</th><th>Tickets</th><th>Resolved</th><th>Avg Resolution Hrs</th>
            <th>SLA</th><th>FCR</th><th>CSAT</th><th>Reopened</th><th>Rank</th>
          </tr>
        </thead>
        <tbody>{''.join(table_rows)}</tbody>
      </table>
    """


def _exception_table(rows: list[dict[str, Any]]) -> str:
    table_rows = []
    for row in rows[:12]:
        table_rows.append(
            "<tr>"
            f"<td>{html.escape(str(row['region']))}</td>"
            f"<td><span class=\"pill risk\">{html.escape(str(row['status']))}</span></td>"
            f"<td>{html.escape(str(row['delay_reason']))}</td>"
            f"<td>{row['delivery_count']}</td>"
            f"<td>{_percent(row['region_status_pct'])}</td>"
            f"<td>{row['linked_support_tickets']}</td>"
            "</tr>"
        )
    return f"""
      <table>
        <thead>
          <tr>
            <th>Region</th><th>Status</th><th>Delay Reason</th><th>Count</th><th>Region Mix</th><th>Linked Tickets</th>
          </tr>
        </thead>
        <tbody>{''.join(table_rows)}</tbody>
      </table>
    """


def _backlog_table(rows: list[dict[str, Any]]) -> str:
    table_rows = []
    for row in rows:
        table_rows.append(
            "<tr>"
            f"<td>{html.escape(str(row['severity']))}</td>"
            f"<td>{html.escape(str(row['status']))}</td>"
            f"<td>{row['ticket_count']}</td>"
            f"<td>{row['avg_age_hours']}</td>"
            "</tr>"
        )
    return f"""
      <table>
        <thead>
          <tr><th>Severity</th><th>Status</th><th>Tickets</th><th>Avg Age Hrs</th></tr>
        </thead>
        <tbody>{''.join(table_rows)}</tbody>
      </table>
    """


def _percent(value: object) -> str:
    return f"{value if value is not None else 0}%"


def _as_float(value: object) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0

