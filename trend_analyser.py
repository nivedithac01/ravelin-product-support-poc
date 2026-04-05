"""Support trend analysis and proactive client risk flagging for Ravelin support."""
from collections import Counter
from typing import Dict, List

from models import ClientPerformance, ClientQuery, Priority, QueryType


def analyse_query_trends(queries: List[ClientQuery]) -> Dict:
    """
    Analyse query data to identify volume trends, top issue types,
    and which teams are most loaded.
    """
    if not queries:
        return {
            "total": 0,
            "open": 0,
            "resolved": 0,
            "by_type": {},
            "by_priority": {},
            "by_team": {},
            "by_channel": {},
        }

    type_counts = Counter(q.query_type.value for q in queries)
    priority_counts = Counter(q.priority.value for q in queries)
    team_counts = Counter(q.assigned_team for q in queries if q.assigned_team)
    channel_counts = Counter(q.channel for q in queries)
    open_count = sum(1 for q in queries if q.is_open)

    return {
        "total": len(queries),
        "open": open_count,
        "resolved": len(queries) - open_count,
        "by_type": dict(type_counts),
        "by_priority": dict(priority_counts),
        "by_team": dict(team_counts),
        "by_channel": dict(channel_counts),
    }


def get_top_query_type(queries: List[ClientQuery]) -> QueryType:
    """Return the most frequent query type in the given list."""
    if not queries:
        return QueryType.REPORTING
    counts = Counter(q.query_type for q in queries)
    return counts.most_common(1)[0][0]


def compute_client_performance(
    client_name: str, queries: List[ClientQuery]
) -> ClientPerformance:
    """
    Compute performance metrics for a single client.
    Used to generate KPI reports and identify at-risk clients.
    """
    client_queries = [q for q in queries if q.client_name == client_name]
    open_queries = [q for q in client_queries if q.is_open]

    resolved = [q for q in client_queries if q.resolved_at is not None]
    avg_resolution = (
        sum(q.resolution_hours for q in resolved) / len(resolved)
        if resolved
        else 0.0
    )

    sla_breaches = sum(1 for q in resolved if q.sla_breached)

    fp_queries = [q for q in client_queries if q.query_type == QueryType.FALSE_POSITIVE]
    fp_rate = (len(fp_queries) / len(client_queries) * 100) if client_queries else 0.0

    top_type = get_top_query_type(client_queries)

    return ClientPerformance(
        client_name=client_name,
        total_queries=len(client_queries),
        open_queries=len(open_queries),
        false_positive_rate_pct=round(fp_rate, 1),
        avg_resolution_hours=round(avg_resolution, 1),
        sla_breach_count=sla_breaches,
        top_query_type=top_type,
    )


def flag_at_risk_clients(queries: List[ClientQuery]) -> List[ClientPerformance]:
    """
    Proactively identify clients whose support metrics indicate risk:
    - High false positive rates (>15%)
    - 3+ open queries
    - 2+ SLA breaches
    Returns a list of at-risk ClientPerformance objects, sorted by urgency.
    """
    clients = list({q.client_name for q in queries})
    performances = [compute_client_performance(name, queries) for name in clients]
    at_risk = [p for p in performances if p.is_at_risk]
    # Sort by open queries descending, then SLA breaches descending
    at_risk.sort(key=lambda p: (-p.open_queries, -p.sla_breach_count))
    return at_risk


def generate_client_kpi_report(client_name: str, queries: List[ClientQuery]) -> str:
    """
    Generate a plain-text KPI report for a client — mirrors the reporting
    Ravelin's Product Support team provides to clients.
    """
    perf = compute_client_performance(client_name, queries)
    client_qs = [q for q in queries if q.client_name == client_name]
    risk_flag = " [AT RISK]" if perf.is_at_risk else ""

    lines = [
        f"=== Client KPI Report: {client_name}{risk_flag} ===",
        f"Total queries:          {perf.total_queries}",
        f"Open queries:           {perf.open_queries}",
        f"Avg resolution time:    {perf.avg_resolution_hours:.1f} hours",
        f"SLA breaches:           {perf.sla_breach_count}",
        f"False positive rate:    {perf.false_positive_rate_pct:.1f}%",
        f"Most frequent issue:    {perf.top_query_type.value}",
        "",
        "Recent open queries:",
    ]

    for q in client_qs:
        if q.is_open:
            lines.append(f"  [{q.priority.value}] {q.query_id}: {q.subject[:60]}")

    return "\n".join(lines)
