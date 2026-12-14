import json
from pathlib import Path

from supplymind.audit.audit_service import AUDIT_FILE


# ============================================================
# 1. LOAD AUDIT EVENTS
# ============================================================

def load_audit_events():

    if not AUDIT_FILE.exists():
        return []

    events = []

    with open(AUDIT_FILE, "r", encoding="utf-8") as file:

        for line_number, line in enumerate(file, start=1):

            if not line.strip():
                continue

            try:

                event = json.loads(line)

                events.append(event)

            except json.JSONDecodeError:

                print(
                    f"[AUDIT WARNING] Invalid JSON "
                    f"at line {line_number}"
                )

    return events


# ============================================================
# 2. GET PURCHASE ORDER HISTORY
# ============================================================

def get_purchase_order_history(purchase_order_id):

    events = load_audit_events()

    history = [

        event
        for event in events
        if event.get("purchase_order_id") == purchase_order_id

    ]

    history.sort(
        key=lambda event: event.get("occurred_at", "")
    )

    return history


# ============================================================
# 3. GET WORKFLOW THREAD HISTORY
# ============================================================

def get_thread_history(thread_id):

    events = load_audit_events()

    history = [

        event
        for event in events
        if event.get("thread_id") == thread_id

    ]

    history.sort(
        key=lambda event: event.get("occurred_at", "")
    )

    return history


# ============================================================
# 4. FILTER EVENTS BY EVENT TYPE
# ============================================================

def get_events_by_type(event_type):

    events = load_audit_events()

    return [

        event
        for event in events
        if event.get("event_type") == event_type

    ]


# ============================================================
# 5. DISPLAY PURCHASE ORDER HISTORY
# ============================================================

def display_purchase_order_history(purchase_order_id):

    history = get_purchase_order_history(
        purchase_order_id
    )

    if not history:

        print("\nNo audit history found.")

        return

    print("\n" + "=" * 65)

    print("SUPPLYMIND PROCUREMENT AUDIT HISTORY")

    print("=" * 65)

    print(f"\nPurchase Order ID: {purchase_order_id}")

    print("\nEVENT TIMELINE")

    print("-" * 65)

    for index, event in enumerate(history, start=1):

        print(f"\nEvent #{index}")

        print(f"Type        : {event.get('event_type')}")

        print(f"Actor       : {event.get('actor')}")

        print(f"Description : {event.get('description')}")

        print(f"Timestamp   : {event.get('occurred_at')}")

        print(f"Details     : {event.get('details')}")

    print("\n" + "=" * 65)


# ============================================================
# 6. DISPLAY ALL AUDIT EVENTS
# ============================================================

def display_all_audit_events():

    events = load_audit_events()

    if not events:

        print("\nNo audit events found.")

        return

    print("\nTOTAL AUDIT EVENTS:", len(events))

    for event in events:

        print(

            event.get("occurred_at"),
            "|",
            event.get("purchase_order_id"),
            "|",
            event.get("event_type"),
            "|",
            event.get("actor")

        )


# ============================================================
# 7. TEST ENTRY POINT
# ============================================================

if __name__ == "__main__":

    display_all_audit_events()

    # Replace with an actual purchase order ID
    # from your procurement_audit.jsonl file.

    # display_purchase_order_history("PO-2026-001")