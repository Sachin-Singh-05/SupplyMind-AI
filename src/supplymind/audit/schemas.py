from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field, ConfigDict


AuditEventType = Literal[
    "PO_CREATED",
    "POLICY_VALIDATED",
    "APPROVED",
    "REJECTED",
    "MODIFIED",
    "REVALIDATED",
    "EXECUTION_ATTEMPTED",
    "EXECUTED",
    "EXECUTION_FAILED",
    "BLOCKED"
]


class ProcurementAuditEvent(BaseModel):

    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    thread_id: str

    purchase_order_id: str

    event_type: AuditEventType

    actor: str

    description: str

    details: dict = Field(default_factory=dict)

    occurred_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )