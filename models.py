"""Shared data models for the Ravelin Product Support Analytics Toolkit."""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class Priority(Enum):
    P1 = "P1"  # Critical — immediate response required
    P2 = "P2"  # High — same-day resolution
    P3 = "P3"  # Medium — next business day
    P4 = "P4"  # Low — best effort


class QueryType(Enum):
    FRAUD_SCORE = "Fraud Score"          # Client questions about ML fraud score output
    FALSE_POSITIVE = "False Positive"    # Legitimate transactions blocked
    INTEGRATION = "Integration"          # API/webhook connectivity issues
    ACCOUNT_BLOCK = "Account Block"      # User accounts being incorrectly flagged
    PERFORMANCE = "Performance"          # Latency / throughput degradation
    TRAINING_REQUEST = "Training"        # Client wants product training session
    REPORTING = "Reporting"              # Dashboard / analytics query


class QueryStatus(Enum):
    OPEN = "Open"
    INVESTIGATING = "Investigating"
    AWAITING_CLIENT = "Awaiting Client"
    ESCALATED = "Escalated"
    RESOLVED = "Resolved"


@dataclass
class ClientQuery:
    query_id: str
    client_name: str
    query_type: QueryType
    priority: Priority
    status: QueryStatus
    subject: str
    created_at: datetime
    channel: str  # slack / email / video_call
    assigned_team: Optional[str] = None  # Investigations / Detection / Integrations / Product
    resolved_at: Optional[datetime] = None

    @property
    def is_open(self) -> bool:
        return self.status not in (QueryStatus.RESOLVED,)

    @property
    def resolution_hours(self) -> Optional[float]:
        if self.resolved_at is None:
            return None
        delta = self.resolved_at - self.created_at
        return delta.total_seconds() / 3600

    @property
    def sla_target_hours(self) -> float:
        targets = {
            Priority.P1: 2.0,
            Priority.P2: 8.0,
            Priority.P3: 24.0,
            Priority.P4: 72.0,
        }
        return targets[self.priority]

    @property
    def sla_breached(self) -> Optional[bool]:
        """Returns True if resolved but breached SLA, False if met, None if still open."""
        if self.resolved_at is None:
            return None
        return (self.resolution_hours or 0) > self.sla_target_hours


@dataclass
class ClientPerformance:
    client_name: str
    total_queries: int
    open_queries: int
    false_positive_rate_pct: float   # % of fraud decisions that are false positives
    avg_resolution_hours: float
    sla_breach_count: int
    top_query_type: QueryType

    @property
    def is_at_risk(self) -> bool:
        """Flag if client has high false positives, many open queries, or SLA breaches."""
        return (
            self.false_positive_rate_pct > 15.0
            or self.open_queries >= 3
            or self.sla_breach_count >= 2
        )
