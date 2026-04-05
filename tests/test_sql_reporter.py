"""Tests for SQL-style querying and structured reporting."""
import pytest
from datetime import datetime, timedelta
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import ClientQuery, Priority, QueryStatus, QueryType
from query_tracker import get_sample_queries
from sql_reporter import (
    select_by_priority,
    select_by_status,
    select_by_type,
    select_by_date_range,
    select_by_channel,
    count_by_type,
    avg_resolution_by_priority,
    sla_breach_summary,
    top_n_clients_by_query_volume,
    generate_support_summary_report,
)


def make_query(
    query_id="Q-T",
    client_name="TestClient",
    query_type=QueryType.FRAUD_SCORE,
    priority=Priority.P3,
    status=QueryStatus.OPEN,
    channel="email",
    hours_ago=2,
    resolved_hours_ago=None,
):
    now = datetime.now()
    resolved_at = (now - timedelta(hours=resolved_hours_ago)) if resolved_hours_ago else None
    return ClientQuery(
        query_id=query_id,
        client_name=client_name,
        query_type=query_type,
        priority=priority,
        status=status if resolved_at is None else QueryStatus.RESOLVED,
        subject="Test",
        created_at=now - timedelta(hours=hours_ago),
        channel=channel,
        resolved_at=resolved_at,
    )


class TestSelectFilters:
    def test_select_by_priority_p1(self):
        queries = [make_query(priority=Priority.P1), make_query(priority=Priority.P2)]
        result = select_by_priority(queries, Priority.P1)
        assert len(result) == 1
        assert result[0].priority == Priority.P1

    def test_select_by_status_open(self):
        queries = [
            make_query(status=QueryStatus.OPEN),
            make_query(hours_ago=4, resolved_hours_ago=1),
        ]
        result = select_by_status(queries, QueryStatus.OPEN)
        assert len(result) == 1

    def test_select_by_type(self):
        queries = [
            make_query(query_type=QueryType.INTEGRATION),
            make_query(query_type=QueryType.FRAUD_SCORE),
            make_query(query_type=QueryType.INTEGRATION),
        ]
        result = select_by_type(queries, QueryType.INTEGRATION)
        assert len(result) == 2

    def test_select_by_date_range(self):
        now = datetime.now()
        old = make_query(hours_ago=48)
        recent = make_query(hours_ago=1)
        start = now - timedelta(hours=5)
        result = select_by_date_range([old, recent], start, now)
        assert len(result) == 1
        assert result[0] is recent

    def test_select_by_channel_slack(self):
        queries = [make_query(channel="slack"), make_query(channel="email"), make_query(channel="slack")]
        result = select_by_channel(queries, "slack")
        assert len(result) == 2

    def test_select_empty_list(self):
        assert select_by_priority([], Priority.P1) == []
        assert select_by_status([], QueryStatus.OPEN) == []


class TestAggregates:
    def test_count_by_type(self):
        queries = [
            make_query(query_type=QueryType.FRAUD_SCORE),
            make_query(query_type=QueryType.FRAUD_SCORE),
            make_query(query_type=QueryType.FALSE_POSITIVE),
        ]
        result = count_by_type(queries)
        assert result["Fraud Score"] == 2
        assert result["False Positive"] == 1

    def test_avg_resolution_by_priority(self):
        queries = [
            make_query(priority=Priority.P2, hours_ago=8, resolved_hours_ago=4),  # 4hrs
            make_query(priority=Priority.P2, hours_ago=6, resolved_hours_ago=2),  # 4hrs
        ]
        result = avg_resolution_by_priority(queries)
        assert "P2" in result
        assert result["P2"] == pytest.approx(4.0, abs=0.1)

    def test_avg_resolution_excludes_open(self):
        queries = [
            make_query(priority=Priority.P3, hours_ago=5, resolved_hours_ago=2),
            make_query(priority=Priority.P3, status=QueryStatus.OPEN),
        ]
        result = avg_resolution_by_priority(queries)
        # Only one resolved query, so avg should reflect only that one
        assert "P3" in result

    def test_sla_breach_summary_counts(self):
        # P1 target = 2hrs
        met = make_query(priority=Priority.P1, hours_ago=2, resolved_hours_ago=1)      # 1hr < 2hr target ✓
        breached = make_query(priority=Priority.P1, hours_ago=6, resolved_hours_ago=1) # 5hrs > 2hr target ✗
        result = sla_breach_summary([met, breached])
        assert result["sla_met"] == 1
        assert result["sla_breached"] == 1
        assert result["breach_rate_pct"] == 50.0

    def test_sla_breach_summary_empty(self):
        result = sla_breach_summary([])
        assert result["total_resolved"] == 0
        assert result["breach_rate_pct"] == 0.0

    def test_top_n_clients(self):
        queries = [
            make_query(client_name="A"),
            make_query(client_name="A"),
            make_query(client_name="A"),
            make_query(client_name="B"),
            make_query(client_name="B"),
            make_query(client_name="C"),
        ]
        result = top_n_clients_by_query_volume(queries, n=2)
        assert len(result) == 2
        assert result[0]["client"] == "A"
        assert result[0]["query_count"] == 3


class TestSupportSummaryReport:
    def test_report_contains_total(self):
        queries = get_sample_queries()
        report = generate_support_summary_report(queries)
        assert "Total queries" in report

    def test_report_contains_sla_section(self):
        queries = get_sample_queries()
        report = generate_support_summary_report(queries)
        assert "SLA performance" in report

    def test_report_contains_top_clients_section(self):
        queries = get_sample_queries()
        report = generate_support_summary_report(queries)
        assert "Top clients" in report

    def test_empty_queries_report_shows_zero(self):
        report = generate_support_summary_report([])
        assert "0" in report
