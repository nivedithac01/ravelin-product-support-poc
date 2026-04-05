# Ravelin Product Support Analytics Toolkit

A Python toolkit demonstrating the core workflows of a Product Support Analyst at Ravelin — where client support meets data science.

## What It Demonstrates

This project directly mirrors Ravelin's Product Support responsibilities:

| JD Requirement | Module |
|---|---|
| Investigate client queries via Slack, email, video calls | `query_tracker.py` — query classification, routing, SLA tracking |
| Analyse support data to identify trends, proactively flag issues | `trend_analyser.py` — trend analysis, at-risk client detection |
| Identify client KPIs and report back on performance | `trend_analyser.py` — `generate_client_kpi_report()` |
| SQL proficiency for data analysis | `sql_reporter.py` — SQL-style SELECT, GROUP BY, aggregate queries |
| Generate structured stakeholder reports | `sql_reporter.py` — `generate_support_summary_report()` |

## Architecture

```
ravelin-product-support-poc/
├── models.py           # ClientQuery, ClientPerformance, Priority, QueryType enums
├── query_tracker.py    # Query lifecycle management, SLA tracking, team routing
├── trend_analyser.py   # Trend analysis, at-risk client flagging, KPI reports
├── sql_reporter.py     # SQL-style filtering and aggregate reporting
└── tests/
    ├── test_query_tracker.py    (28 tests)
    ├── test_trend_analyser.py   (17 tests)
    └── test_sql_reporter.py     (18 tests)
```

## Query Types

- **Fraud Score** — Client questions about ML model fraud score outputs
- **False Positive** — Legitimate transactions incorrectly blocked
- **Integration** — API/webhook connectivity issues
- **Account Block** — User accounts being incorrectly flagged
- **Performance** — Latency or throughput degradation
- **Training** — Client onboarding or product training requests
- **Reporting** — Dashboard and analytics queries

## SLA Targets

| Priority | Target |
|---|---|
| P1 (Critical) | 2 hours |
| P2 (High) | 8 hours |
| P3 (Medium) | 24 hours |
| P4 (Low) | 72 hours |

## At-Risk Client Detection

A client is flagged as at-risk when any of these are true:
- False positive rate > 15%
- 3 or more open queries
- 2 or more SLA breaches

## Quick Start

```bash
pip install pytest
pytest tests/ -v
```

## Example Output

```
=== Client KPI Report: CheckoutNow [AT RISK] ===
Total queries:          2
Open queries:           1
Avg resolution time:    2.0 hours
SLA breaches:           0
False positive rate:    50.0%
Most frequent issue:    False Positive

Recent open queries:
  [P1] Q-1002: 30% of UK transactions blocked in last 2 hours — urgent
```
