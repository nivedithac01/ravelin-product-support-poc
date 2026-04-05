"""Tests for support trend analysis and client risk flagging."""
import pytest
from datetime import datetime, timedelta
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import ClientQuery, ClientPerformance, Priority, QueryStatus, QueryType
from query_tracker import get_sample_queries
from trend_analyser import (
    analyse_query_trends,
    compute_client_performance,
    flag_at_risk_clients,
    generate_client_kpi_report,
    get_top_query_type,
)


def make_query(
    client_name="TestClient",
    query_type=QueryType.FRAUD_SCORE,
    priority=Priority.P3,
    status=QueryStatus.OPEN,
    hours_ago=2,
    resolved_hours_ago=None,
    assigned_team=None,
    channel="email",
):
    now = datetime.now()
    resolved_at = (now - timedelta(hours=resolved_hours_ago)) if resolved_hours_ago else None
    q = ClientQuery(
        query_id=f"Q-{id(client_name)}-{hours_ago}",
        client_name=client_name,
        query_type=query_type,
        priority=priority,
        status=status if resolved_at is None else QueryStatus.RESOLVED,
        subject="Test query",
        created_at=now - timedelta(hours=hours_ago),
        channel=channel,
        assigned_team=assigned_team,
        resolved_at=resolved_at,
    )
    return q


class TestAnalyseQueryTrends:
    def test_empty_returns_zero_total(self):
        result = analyse_query_trends([])
        assert result["total"] == 0

    def test_total_count_correct(self):
        queries = [make_query() for _ in range(5)]
        result = analyse_query_trends(queries)
        assert result["total"] == 5

    def test_open_count_correct(self):
        queries = [
            make_query(status=QueryStatus.OPEN),
            make_query(hours_ago=4, resolved_hours_ago=2),
        ]
        result = analyse_query_trends(queries)
        assert result["open"] == 1
        assert result["resolved"] == 1

    def test_by_type_counts(self):
        queries = [
            make_query(query_type=QueryType.FRAUD_SCORE),
            make_query(query_type=QueryType.FRAUD_SCORE),
            make_query(query_type=QueryType.INTEGRATION),
        ]
        result = analyse_query_trends(queries)
        assert result["by_type"]["Fraud Score"] == 2
        assert result["by_type"]["Integration"] == 1

    def test_by_channel_counts(self):
        queries = [make_query(channel="slack"), make_query(channel="email"), make_query(channel="slack")]
        result = analyse_query_trends(queries)
        assert result["by_channel"]["slack"] == 2


class TestClientPerformance:
    def test_correct_total_queries(self):
        queries = [make_query(client_name="A") for _ in range(4)]
        queries += [make_query(client_name="B") for _ in range(2)]
        perf = compute_client_performance("A", queries)
        assert perf.total_queries == 4

    def test_false_positive_rate_calculation(self):
        queries = [
            make_query(client_name="C", query_type=QueryType.FALSE_POSITIVE),
            make_query(client_name="C", query_type=QueryType.FALSE_POSITIVE),
            make_query(client_name="C", query_type=QueryType.FRAUD_SCORE),
            make_query(client_name="C", query_type=QueryType.INTEGRATION),
        ]
        perf = compute_client_performance("C", queries)
        assert perf.false_positive_rate_pct == 50.0

    def test_zero_false_positives(self):
        queries = [make_query(client_name="D", query_type=QueryType.TRAINING_REQUEST) for _ in range(3)]
        perf = compute_client_performance("D", queries)
        assert perf.false_positive_rate_pct == 0.0

    def test_avg_resolution_hours(self):
        queries = [
            make_query(client_name="E", hours_ago=4, resolved_hours_ago=2),  # 2hrs
            make_query(client_name="E", hours_ago=6, resolved_hours_ago=2),  # 4hrs
        ]
        perf = compute_client_performance("E", queries)
        assert perf.avg_resolution_hours == pytest.approx(3.0, abs=0.1)

    def test_at_risk_high_false_positive_rate(self):
        queries = [
            make_query(client_name="F", query_type=QueryType.FALSE_POSITIVE),
            make_query(client_name="F", query_type=QueryType.FALSE_POSITIVE),
            make_query(client_name="F", query_type=QueryType.FALSE_POSITIVE),
            make_query(client_name="F", query_type=QueryType.FRAUD_SCORE),
        ]
        perf = compute_client_performance("F", queries)
        assert perf.false_positive_rate_pct > 15.0
        assert perf.is_at_risk is True

    def test_not_at_risk_normal_client(self):
        # Single resolved query, no FP, no breaches
        queries = [make_query(client_name="G", hours_ago=5, resolved_hours_ago=2)]
        perf = compute_client_performance("G", queries)
        assert perf.is_at_risk is False

    def test_at_risk_many_open_queries(self):
        queries = [make_query(client_name="H", status=QueryStatus.OPEN) for _ in range(3)]
        perf = compute_client_performance("H", queries)
        assert perf.open_queries >= 3
        assert perf.is_at_risk is True


class TestFlagAtRiskClients:
    def test_no_at_risk_returns_empty(self):
        queries = [make_query(client_name="Safe", hours_ago=5, resolved_hours_ago=2)]
        result = flag_at_risk_clients(queries)
        assert len(result) == 0

    def test_at_risk_client_detected(self):
        queries = [
            make_query(client_name="Risky", query_type=QueryType.FALSE_POSITIVE),
            make_query(client_name="Risky", query_type=QueryType.FALSE_POSITIVE),
            make_query(client_name="Risky", query_type=QueryType.FALSE_POSITIVE),
            make_query(client_name="Risky", query_type=QueryType.FRAUD_SCORE),
        ]
        result = flag_at_risk_clients(queries)
        assert any(p.client_name == "Risky" for p in result)

    def test_sample_queries_flag_at_risk_clients(self):
        queries = get_sample_queries()
        # CheckoutNow has a P1 false_positive — should be at risk
        result = flag_at_risk_clients(queries)
        at_risk_names = [p.client_name for p in result]
        assert len(at_risk_names) >= 1


class TestGetTopQueryType:
    def test_returns_most_frequent_type(self):
        queries = [
            make_query(query_type=QueryType.FRAUD_SCORE),
            make_query(query_type=QueryType.FRAUD_SCORE),
            make_query(query_type=QueryType.INTEGRATION),
        ]
        assert get_top_query_type(queries) == QueryType.FRAUD_SCORE

    def test_empty_returns_default(self):
        result = get_top_query_type([])
        assert isinstance(result, QueryType)


class TestClientKPIReport:
    def test_report_contains_client_name(self):
        queries = [make_query(client_name="PaySphere")]
        report = generate_client_kpi_report("PaySphere", queries)
        assert "PaySphere" in report

    def test_report_contains_at_risk_flag_when_at_risk(self):
        queries = [make_query(client_name="Risky", status=QueryStatus.OPEN) for _ in range(3)]
        report = generate_client_kpi_report("Risky", queries)
        assert "AT RISK" in report

    def test_report_no_at_risk_for_safe_client(self):
        queries = [make_query(client_name="Safe", hours_ago=5, resolved_hours_ago=2)]
        report = generate_client_kpi_report("Safe", queries)
        assert "AT RISK" not in report
