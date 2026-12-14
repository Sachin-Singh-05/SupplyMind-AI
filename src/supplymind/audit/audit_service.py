import json

from pathlib import Path

from supplymind.audit.schemas import ProcurementAuditEvent


BASE_DIR = Path(__file__).resolve().parents[3]

AUDIT_DIR = BASE_DIR / "data" / "audit"

AUDIT_FILE = AUDIT_DIR / "procurement_audit.jsonl"


def record_audit_event(event: ProcurementAuditEvent):

    AUDIT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    event_data = event.model_dump(mode="json")

    with open(AUDIT_FILE, "a", encoding="utf-8") as file:

        file.write(
            json.dumps(event_data) + "\n"
        )

    return event_data

def create_audit_event(
    thread_id: str,
    purchase_order_id: str,
    event_type: str,
    actor: str,
    description: str,
    details: dict = None
):

    event = ProcurementAuditEvent(

        thread_id=thread_id,

        purchase_order_id=purchase_order_id,

        event_type=event_type,

        actor=actor,

        description=description,

        details=details or {}
    )

    return record_audit_event(event)