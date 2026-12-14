from uuid import uuid4
from typing import Any

from langgraph.types import Command

from supplymind.graph.workflow import build_supplymind_graph

from supplymind.approvals.schemas import ApprovalDecision


# ============================================================
# GRAPH INITIALIZATION
# ============================================================

print("\n[API] Initializing SupplyMind LangGraph...")

supplymind_graph = build_supplymind_graph()

print("[API] LangGraph initialized successfully.")


# ============================================================
# SERIALIZATION
# ============================================================

def make_json_safe(value: Any):

    if value is None:
        return None

    if isinstance(value, (str, int, float, bool)):
        return value

    if isinstance(value, dict):

        return {
            str(key): make_json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple, set)):

        return [
            make_json_safe(item)
            for item in value
        ]

    if hasattr(value, "model_dump"):

        return make_json_safe(
            value.model_dump(mode="json")
        )

    if hasattr(value, "dict"):

        return make_json_safe(
            value.dict()
        )

    return str(value)


# ============================================================
# INTERRUPT EXTRACTION
# ============================================================

def extract_interrupts(snapshot):

    pending_interrupts = []

    for task in getattr(snapshot, "tasks", []):

        for interrupt in getattr(task, "interrupts", []):

            pending_interrupts.append(
                make_json_safe(
                    getattr(
                        interrupt,
                        "value",
                        interrupt
                    )
                )
            )

    return pending_interrupts


# ============================================================
# WORKFLOW RESPONSE BUILDER
# ============================================================

def build_workflow_response(
    thread_id: str,
    snapshot
):

    state = snapshot.values or {}

    interrupts = extract_interrupts(snapshot)

    if interrupts:

        workflow_status = "WAITING_FOR_APPROVAL"

    elif state.get("execution_status"):

        workflow_status = state.get("execution_status")

    else:

        workflow_status = "RUNNING"

    return {

        "thread_id": thread_id,

        "workflow_status": workflow_status,

        "approval_status": state.get(
            "approval_status"
        ),

        "pending_interrupts": interrupts,

        "result": make_json_safe({

            "supervisor_reasoning": state.get(
                "supervisor_reasoning"
            ),

            "selected_agents": state.get(
                "selected_agents",
                []
            ),

            "demand_analysis": state.get(
                "demand_analysis"
            ),

            "inventory_analysis": state.get(
                "inventory_analysis"
            ),

            "supplier_analysis": state.get(
                "supplier_analysis"
            ),

            "risk_analysis": state.get(
                "risk_analysis"
            ),

            "procurement_analysis": state.get(
                "procurement_analysis"
            ),

            "purchase_order_draft": state.get(
                "purchase_order_draft"
            ),

            "policy_validation": state.get(
                "policy_validation"
            ),

            "approval_decision": state.get(
                "approval_decision"
            ),

            "execution_result": state.get(
                "execution_result"
            ),

            "final_response": state.get(
                "final_response"
            ),

            "errors": state.get("errors", []),

            "warnings": state.get("warnings", [])

        })

    }


# ============================================================
# THREAD CONFIGURATION
# ============================================================

def get_thread_config(thread_id: str):

    return {
        "configurable": {
            "thread_id": thread_id
        }
    }


# ============================================================
# START WORKFLOW
# ============================================================

def start_workflow(
    user_query: str,
    procurement_budget: float,
    procurement_products: list[dict]
):

    thread_id = str(uuid4())

    config = get_thread_config(thread_id)

    initial_state = {

        "user_query": user_query,

        "selected_agents": [],

        "procurement_products": procurement_products,

        "procurement_budget": procurement_budget,

        "errors": [],

        "warnings": [],

        "execution_status": "STARTED"

    }

    print("\n[API] Starting SupplyMind workflow...")

    print("[API] Thread ID:", thread_id)

    supplymind_graph.invoke(
        initial_state,
        config=config
    )

    snapshot = supplymind_graph.get_state(
        config
    )

    return build_workflow_response(
        thread_id=thread_id,
        snapshot=snapshot
    )


# ============================================================
# GET WORKFLOW STATUS
# ============================================================

def get_workflow_status(thread_id: str):

    config = get_thread_config(thread_id)

    snapshot = supplymind_graph.get_state(
        config
    )

    if not snapshot.values and not snapshot.tasks:

        return None

    return build_workflow_response(
        thread_id=thread_id,
        snapshot=snapshot
    )


# ============================================================
# GET PENDING APPROVAL
# ============================================================

def get_pending_approval(thread_id: str):

    config = get_thread_config(thread_id)

    snapshot = supplymind_graph.get_state(
        config
    )

    if not snapshot.values and not snapshot.tasks:

        return None

    interrupts = extract_interrupts(snapshot)

    if not interrupts:

        return {
            "thread_id": thread_id,
            "workflow_status": build_workflow_response(
                thread_id,
                snapshot
            )["workflow_status"],
            "approval_pending": False,
            "approval_request": None
        }

    return {

        "thread_id": thread_id,

        "workflow_status": "WAITING_FOR_APPROVAL",

        "approval_pending": True,

        "approval_request": interrupts[0]

    }


# ============================================================
# SUBMIT HUMAN APPROVAL
# ============================================================

def submit_approval(
    thread_id: str,
    decision: ApprovalDecision
):

    config = get_thread_config(thread_id)

    # --------------------------------------------------------
    # 1. RETRIEVE EXISTING WORKFLOW
    # --------------------------------------------------------

    snapshot = supplymind_graph.get_state(
        config
    )

    if not snapshot.values and not snapshot.tasks:

        return None

    # --------------------------------------------------------
    # 2. VERIFY PENDING INTERRUPT
    # --------------------------------------------------------

    interrupts = extract_interrupts(snapshot)

    if not interrupts:

        return {
            "conflict": True,
            "message": (
                "This workflow is not currently waiting "
                "for human approval."
            )
        }

    # --------------------------------------------------------
    # 3. SERIALIZE APPROVAL DECISION
    # --------------------------------------------------------

    resume_payload = decision.model_dump(
        mode="json"
    )

    print("\n[API] Resuming SupplyMind workflow...")

    print("[API] Thread ID:", thread_id)

    print(
        "[API] Human decision:",
        decision.decision
    )

    # --------------------------------------------------------
    # 4. RESUME LANGGRAPH
    # --------------------------------------------------------

    supplymind_graph.invoke(

        Command(
            resume=resume_payload
        ),

        config=config

    )

    # --------------------------------------------------------
    # 5. RETRIEVE UPDATED WORKFLOW STATE
    # --------------------------------------------------------

    updated_snapshot = supplymind_graph.get_state(
        config
    )

    return build_workflow_response(
        thread_id=thread_id,
        snapshot=updated_snapshot
    )