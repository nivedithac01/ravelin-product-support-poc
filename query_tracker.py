"""Client query tracking and SLA management for Ravelin product support."""
from datetime import datetime, timedelta
from typing import List

from models import ClientQuery, Priority, QueryStatus, QueryType


def get_sample_queries() -> List[ClientQuery]:
    """Return a realistic set of client support queries across fraud-detection scenarios."""
    now = datetime.now()
    return [
        ClientQuery(
            query_id="Q-1001",
            client_name="PaySphere",
            query_type=QueryType.FRAUD_SCORE,
            priority=Priority.P2,
            status=QueryStatus.INVESTIGATING,
            subject="Why is our fraud score threshold triggering on low-risk cards?",
            created_at=now - timedelta(hours=5),
            channel="slack",
            assigned_team="Detection",
        ),
        ClientQuery(
            query_id="Q-1002",
            client_name="CheckoutNow",
            query_type=QueryType.FALSE_POSITIVE,
            priority=Priority.P1,
            status=QueryStatus.ESCALATED,
            subject="30% of UK transactions blocked in last 2 hours — urgent",
            created_at=now - timedelta(hours=1),
            channel="email",
            assigned_team="Detection",
        ),
        ClientQuery(
            query_id="Q-1003",
            client_name="MarketHub",
            query_type=QueryType.INTEGRATION,
            priority=Priority.P2,
            status=QueryStatus.OPEN,
            subject="Webhook events not arriving after API key rotation",
            created_at=now - timedelta(hours=3),
            channel="email",
            assigned_team="Integrations",
        ),
        ClientQuery(
            query_id="Q-1004",
            client_name="PaySphere",
            query_type=QueryType.TRAINING_REQUEST,
            priority=Priority.P4,
            status=QueryStatus.OPEN,
            subject="Request onboarding session for 3 new analysts joining next week",
            created_at=now - timedelta(days=1),
            channel="email",
            assigned_team=None,
        ),
        ClientQuery(
            query_id="Q-1005",
            client_name="SwiftPay",
            query_type=QueryType.ACCOUNT_BLOCK,
            priority=Priority.P2,
            status=QueryStatus.AWAITING_CLIENT,
            subject="High-value merchant account being repeatedly blocked",
            created_at=now - timedelta(hours=10),
            channel="video_call",
            assigned_team="Investigations",
        ),
        ClientQuery(
            query_id="Q-1006",
            client_name="CheckoutNow",
            query_type=QueryType.PERFORMANCE,
            priority=Priority.P1,
            status=QueryStatus.RESOLVED,
            subject="Score API latency spike to 4000ms",
            created_at=now - timedelta(hours=8),
            channel="slack",
            assigned_team="Integrations",
            resolved_at=now - timedelta(hours=6),
        ),
        ClientQuery(
            query_id="Q-1007",
            client_name="MarketHub",
            query_type=QueryType.REPORTING,
            priority=Priority.P3,
            status=QueryStatus.RESOLVED,
            subject="Monthly fraud summary dashboard not loading correctly",
            created_at=now - timedelta(days=2),
            channel="email",
            assigned_team="Product",
            resolved_at=now - timedelta(days=1, hours=4),
        ),
        ClientQuery(
            query_id="Q-1008",
            client_name="SwiftPay",
            query_type=QueryType.FALSE_POSITIVE,
            priority=Priority.P2,
            status=QueryStatus.RESOLVED,
            subject="Card-present transactions at EU terminals incorrectly flagged",
            created_at=now - timedelta(days=3),
            channel="email",
            assigned_team="Detection",
            resolved_at=now - timedelta(days=2, hours=14),
        ),
    ]


def classify_query_priority(query: ClientQuery) -> Priority:
    """Return the correct priority for a query based on type and impact signals."""
    if query.query_type == QueryType.FALSE_POSITIVE and "urgent" in query.subject.lower():
        return Priority.P1
    if query.query_type == QueryType.PERFORMANCE:
        return Priority.P1
    if query.query_type in (QueryType.FALSE_POSITIVE, QueryType.ACCOUNT_BLOCK, QueryType.INTEGRATION):
        return Priority.P2
    if query.query_type in (QueryType.FRAUD_SCORE, QueryType.REPORTING):
        return Priority.P3
    if query.query_type == QueryType.TRAINING_REQUEST:
        return Priority.P4
    return Priority.P3


def get_open_queries(queries: List[ClientQuery]) -> List[ClientQuery]:
    """Return all non-resolved queries."""
    return [q for q in queries if q.is_open]


def get_queries_by_client(queries: List[ClientQuery], client_name: str) -> List[ClientQuery]:
    """Filter queries for a specific client."""
    return [q for q in queries if q.client_name == client_name]


def get_queries_by_team(queries: List[ClientQuery], team: str) -> List[ClientQuery]:
    """Filter queries assigned to a specific internal team."""
    return [q for q in queries if q.assigned_team == team]


def get_sla_breached_queries(queries: List[ClientQuery]) -> List[ClientQuery]:
    """Return resolved queries that exceeded their SLA target."""
    return [q for q in queries if q.sla_breached is True]
