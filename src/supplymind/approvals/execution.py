from datetime import datetime, timezone

from supplymind.audit.audit_service import create_audit_event


# ============================================================
# 1. EXECUTE PURCHASE ORDER
# ============================================================

def execute_purchase_order_node(state, config):

    approval_status = state.get("approval_status")

    purchase_order = state.get("purchase_order_draft", {})

    # --------------------------------------------------------
    # STEP 1: HUMAN APPROVAL GATE
    # --------------------------------------------------------

    # Never execute without explicit human approval.
    if approval_status != "APPROVED":

        return {

            "execution_result": {

                "execution_status": "FAILED",

                "message": (
                    "Purchase order cannot execute "
                    "without human approval."
                )

            }

        }

    # --------------------------------------------------------
    # STEP 2: VALIDATE PURCHASE ORDER
    # --------------------------------------------------------

    purchase_order_id = purchase_order.get(
        "purchase_order_id"
    )

    if not purchase_order_id:

        return {

            "approval_status": "FAILED",

            "execution_result": {

                "execution_status": "FAILED",

                "message": "Purchase order ID is missing."

            }

        }

    # --------------------------------------------------------
    # STEP 3: GET WORKFLOW THREAD
    # --------------------------------------------------------

    thread_id = config["configurable"]["thread_id"]

    # --------------------------------------------------------
    # STEP 4: RECORD EXECUTION ATTEMPT
    # --------------------------------------------------------

    create_audit_event(

        thread_id=thread_id,

        purchase_order_id=purchase_order_id,

        event_type="EXECUTION_ATTEMPTED",

        actor="system",

        description=(
            "Purchase order execution initiated "
            "in simulation mode."
        ),

        details={

            "amount": purchase_order.get("total_amount"),

            "currency": purchase_order.get("currency", "INR"),

            "execution_mode": "SIMULATION",

            "approval_status": approval_status

        }

    )

    # --------------------------------------------------------
    # STEP 5: EXECUTE PURCHASE ORDER
    # --------------------------------------------------------

    try:

        # ----------------------------------------------------
        # SIMULATION ONLY
        # ----------------------------------------------------
        # No external supplier or ERP system is contacted.
        # Actual procurement execution will be implemented
        # in a future integration phase.

        execution_result = {

            "purchase_order_id": purchase_order_id,

            "execution_status": "SIMULATED",

            "execution_mode": "SIMULATION",

            "message": (
                "Purchase order successfully processed "
                "in simulation mode."
            ),

            "executed_at": datetime.now(
                timezone.utc
            ).isoformat()

        }

        # ----------------------------------------------------
        # STEP 6: RECORD SUCCESSFUL EXECUTION
        # ----------------------------------------------------

        create_audit_event(

            thread_id=thread_id,

            purchase_order_id=purchase_order_id,

            event_type="EXECUTED",

            actor="system",

            description=(
                "Purchase order successfully processed "
                "in simulation mode."
            ),

            details=execution_result

        )

        # ----------------------------------------------------
        # STEP 7: RETURN UPDATED WORKFLOW STATE
        # ----------------------------------------------------

        return {

            "execution_result": execution_result,

            "approval_status": "EXECUTED"

        }

    # --------------------------------------------------------
    # STEP 8: HANDLE EXECUTION FAILURE
    # --------------------------------------------------------

    except Exception as error:

        create_audit_event(

            thread_id=thread_id,

            purchase_order_id=purchase_order_id,

            event_type="EXECUTION_FAILED",

            actor="system",

            description=(
                "Purchase order execution failed."
            ),

            details={

                "error": str(error),

                "execution_mode": "SIMULATION"

            }

        )

        return {

            "approval_status": "FAILED",

            "execution_result": {

                "purchase_order_id": purchase_order_id,

                "execution_status": "FAILED",

                "message": str(error),

                "failed_at": datetime.now(
                    timezone.utc
                ).isoformat()

            }

        }


# ============================================================
# 2. REJECTED PURCHASE ORDER
# ============================================================

def rejected_purchase_order_node(state):

    purchase_order = state.get(
        "purchase_order_draft", {}
    )

    return {

        "execution_result": {

            "purchase_order_id": purchase_order.get(
                "purchase_order_id"
            ),

            "execution_status": "REJECTED",

            "message": (
                "Purchase order rejected by human reviewer."
            )

        }

    }


# ============================================================
# 3. BLOCKED PURCHASE ORDER
# ============================================================

def blocked_purchase_order_node(state):

    return {

        "execution_result": {

            "execution_status": "FAILED",

            "message": (
                "Purchase order execution blocked."
            )

        }

    }


# ============================================================
# 4. MODIFICATION REQUIRED
# ============================================================

def modification_required_node(state):

    return {

        "execution_result": {

            "execution_status": "FAILED",

            "message": (
                "Human requested modifications. "
                "Execution is paused pending changes."
            )

        }

    }