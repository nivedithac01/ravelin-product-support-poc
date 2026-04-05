"""Tests for client query tracking and SLA management."""
import pytest
from datetime import datetime, timedelta
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import ClientQuery, Priority, QueryStatus, QueryType
from query_tracker import (
    get_sample_queries,
    classify_query_priority,
    get_open_queries,
    get_queries_by_client,
    get_queries_by_team,
    get_sla_breached_queries,
)


def make_query(
    query_id="Q-TEST",
    client_name="TestClient",
    query_type=QueryType.FRAUD_SCORE,
    priority=Priority.P3,
    status=QueryStatus.OPEN,
    subject="Test query",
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
        subject=subject,
        created_at=now - timedelta(hours=hours_ago),
        channel=channel,
        resolved_at=resolved_at,
    )


class TestClientQueryModel:
    def test_open_query_is_open(self):
        q = make_query(status=QueryStatus.OPEN)
        assert q.is_open is True

    def test_resolved_query_is_not_open(self):
        q = make_query(resolved_hours_ago=1, hours_ago=3)
        assert q.is_open is False

    def test_escalated_query_is_open(self):
        q = make_query(status=QueryStatus.ESCALATED)
        assert q.is_open is True

    def test_resolution_hours_calculated(self):
        q = make_query(hours_ago=4, resolved_hours_ago=2)
        assert q.resolution_hours == pytest.approx(2.0, abs=0.05)

    def test_resolution_hours_none_when_open(self):
        q = make_query(status=QueryStatus.OPEN)
        assert q.resolution_hours is None

    def test_p1_sla_target_is_2hrs(self):
        q = make_query(priority=Priority.P1)
        assert q.sla_target_hours == 2.0

    def test_p2_sla_target_is_8hrs(self):
        q = make_query(priority=Priority.P2)
        assert q.sla_target_hours == 8.0

    def test_p3_sla_target_is_24hrs(self):
        q = make_query(priority=Priority.P3)
        assert q.sla_target_hours == 24.0

    def test_p4_sla_target_is_72hrs(self):
        q = make_query(priority=Priority.P4)
        assert q.sla_target_hours == 72.0

    def test_sla_breached_true_when_over_target(self):
        # P1 target = 2hrs; resolved after 5hrs
        q = make_query(priority=Priority.P1, hours_ago=6, resolved_hours_ago=1)
        assert q.sla_breached is True

    def test_sla_breached_false_when_within_target(self):
        # P3 target = 24hrs; resolved after 10hrs
        q = make_query(priority=Priority.P3, hours_ago=12, resolved_hours_ago=2)
        assert q.sla_breached is False

    def test_sla_breached_none_when_open(self):
        q = make_query(status=QueryStatus.OPEN)
        assert q.sla_breached is None


class TestQueryPriorityClassification:
    def test_urgent_false_positive_is_p1(self):
        q = make_query(query_type=QueryType.FALSE_POSITIVE, subject="30% transactions blocked — urgent")
        assert classify_query_priority(q) == Priority.P1

    def test_performance_is_p1(self):
        q = make_query(query_type=QueryType.PERFORMANCE)
        assert classify_query_priority(q) == Priority.P1

    def test_integration_is_p2(self):
        q = make_query(query_type=QueryType.INTEGRATION)
        assert classify_query_priority(q) == Priority.P2

    def test_account_block_is_p2(self):
        q = make_query(query_type=QueryType.ACCOUNT_BLOCK)
        assert classify_query_priority(q) == Priority.P2

    def test_fraud_score_is_p3(self):
        q = make_query(query_type=QueryType.FRAUD_SCORE)
        assert classify_query_priority(q) == Priority.P3

    def test_training_request_is_p4(self):
        q = make_query(query_type=QueryType.TRAINING_REQUEST)
        assert classify_query_priority(q) == Priority.P4


class TestQueryFilters:
    def test_get_open_queries_excludes_resolved(self):
        queries = [
            make_query(status=QueryStatus.OPEN),
            make_query(resolved_hours_ago=1, hours_ago=3),
        ]
        open_qs = get_open_queries(queries)
        assert len(open_qs) == 1
        assert open_qs[0].is_open

    def test_get_queries_by_client(self):
        queries = [
            make_query(client_name="ClientA"),
            make_query(client_name="ClientB"),
            make_query(client_name="ClientA"),
        ]
        result = get_queries_by_client(queries, "ClientA")
        assert len(result) == 2
        assert all(q.client_name == "ClientA" for q in result)

    def test_get_queries_by_team(self):
        q1 = make_query()
        q1.assigned_team = "Detection"
        q2 = make_query()
        q2.assigned_team = "Integrations"
        q3 = make_query()
        q3.assigned_team = "Detection"
        result = get_queries_by_team([q1, q2, q3], "Detection")
        assert len(result) == 2

    def test_empty_list_returns_empty(self):
        assert get_open_queries([]) == []
        assert get_queries_by_client([], "X") == []

    def test_sample_queries_includes_various_types(self):
        queries = get_sample_queries()
        types = {q.query_type for q in queries}
        assert QueryType.FALSE_POSITIVE in types
        assert QueryType.FRAUD_SCORE in types
        assert QueryType.INTEGRATION in types

    def test_get_sla_breached_returns_only_breached(self):
        # P1 target = 2hrs; create one breached (resolved in 5hrs) and one met (resolved in 1hr)
        breached = make_query(priority=Priority.P1, hours_ago=6, resolved_hours_ago=1)
        met = make_query(priority=Priority.P1, hours_ago=2, resolved_hours_ago=1)
        result = get_sla_breached_queries([breached, met])
        assert len(result) == 1
        assert result[0].sla_breached is True
