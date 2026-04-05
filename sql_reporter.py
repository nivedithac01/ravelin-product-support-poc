"""
SQL-style querying and structured reporting for Ravelin support data.

Simulates the kind of analysis a Product Support Analyst at Ravelin
would perform using SQL and Python — querying ticket data to identify
trends, generate client reports, and support product feedback.
"""
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from models import ClientQuery, Priority, QueryStatus, QueryType


# ---------------------------------------------------------------------------
# SQL-style filter helpers (mimic SELECT … WHERE … patterns)
# ---------------------------------------------------------------------------

def select_by_priority(queries: List[ClientQuery], priority: Priority) -> List[ClientQuery]:
    """SELECT * FROM queries WHERE priority = ?"""
    return [q for q in queries if q.priority == priority]


def select_by_status(queries: List[ClientQuery], status: QueryStatus) -> List[ClientQuery]:
    """SELECT * FROM queries WHERE status = ?"""
    return [q for q in queries if q.status == status]


def select_by_type(queries: List[ClientQuery], query_type: QueryType) -> List[ClientQuery]:
    """SELECT * FROM queries WHERE query_type = ?"""
    return [q for q in queries if q.query_type == query_type]


def select_by_date_range(
    queries: List[ClientQuery],
    start: datetime,
    end: datetime,
) -> List[ClientQuery]:
    """SELECT * FROM queries WHERE created_at BETWEEN start AND end"""
    return [q for q in queries if start <= q.created_at <= end]


def select_by_channel(queries: List[ClientQuery], channel: str) -> List[ClientQuery]:
    """SELECT * FROM queries WHERE channel = ?"""
    return [q for q in queries if q.channel == channel]


# ---------------------------------------------------------------------------
# Aggregate functions
# ---------------------------------------------------------------------------

def count_by_type(queries: List[ClientQuery]) -> Dict[str, int]:
    """SELECT query_type, COUNT(*) FROM queries GROUP BY query_type"""
    result: Dict[str, int] = {}
    for q in queries:
        key = q.query_type.value
        result[key] = result.get(key, 0) + 1
    return result


def avg_resolution_by_priority(queries: List[ClientQuery]) -> Dict[str, float]:
    """SELECT priority, AVG(resolution_hours) FROM queries WHERE resolved_at IS NOT NULL GROUP BY priority"""
    totals: Dict[str, float] = {}
    counts: Dict[str, int] = {}
    for q in queries:
        if q.resolution_hours is not None:
            key = q.priority.value
            totals[key] = totals.get(key, 0.0) + q.resolution_hours
            counts[key] = counts.get(key, 0) + 1
    return {k: round(totals[k] / counts[k], 2) for k in totals}


def sla_breach_summary(queries: List[ClientQuery]) -> Dict:
    """Return counts of breached vs met SLA for resolved queries."""
    resolved = [q for q in queries if q.resolved_at is not None]
    breached = [q for q in resolved if q.sla_breached]
    met = [q for q in resolved if not q.sla_breached]
    return {
        "total_resolved": len(resolved),
        "sla_met": len(met),
        "sla_breached": len(breached),
        "breach_rate_pct": round(len(breached) / len(resolved) * 100, 1) if resolved else 0.0,
    }


def top_n_clients_by_query_volume(
    queries: List[ClientQuery], n: int = 5
) -> List[Dict]:
    """
    SELECT client_name, COUNT(*) as query_count
    FROM queries GROUP BY client_name ORDER BY query_count DESC LIMIT n
    """
    counts: Dict[str, int] = {}
    for q in queries:
        counts[q.client_name] = counts.get(q.client_name, 0) + 1
    sorted_clients = sorted(counts.items(), key=lambda x: x[1], reverse=True)
    return [{"client": c, "query_count": n} for c, n in sorted_clients[:n]]


def generate_support_summary_report(queries: List[ClientQuery]) -> str:
    """
    Generate a structured text report covering all key support metrics.
    Mirrors the kind of summary Ravelin's Product Support team sends to stakeholders.
    """
    total = len(queries)
    open_qs = [q for q in queries if q.is_open]
    p1_open = [q for q in open_qs if q.priority == Priority.P1]

    by_type = count_by_type(queries)
    avg_res = avg_resolution_by_priority(queries)
    sla = sla_breach_summary(queries)
    top_clients = top_n_clients_by_query_volume(queries, n=3)

    lines = [
        "=" * 52,
        "  RAVELIN SUPPORT SUMMARY REPORT",
        f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "=" * 52,
        f"  Total queries:      {total}",
        f"  Open:               {len(open_qs)}  (P1 open: {len(p1_open)})",
        f"  Resolved:           {total - len(open_qs)}",
        "",
        "  Query breakdown by type:",
    ]
    for qtype, count in sorted(by_type.items(), key=lambda x: x[1], reverse=True):
        lines.append(f"    {qtype:<22} {count}")

    lines += [
        "",
        "  SLA performance:",
        f"    Met:              {sla['sla_met']}",
        f"    Breached:         {sla['sla_breached']}  ({sla['breach_rate_pct']}%)",
    ]

    if avg_res:
        lines += ["", "  Avg resolution time by priority:"]
        for p, hrs in sorted(avg_res.items()):
            lines.append(f"    {p}: {hrs:.1f} hrs")

    lines += ["", "  Top clients by query volume:"]
    for entry in top_clients:
        lines.append(f"    {entry['client']:<20} {entry['query_count']} queries")

    lines.append("=" * 52)
    return "\n".join(lines)
