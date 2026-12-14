from langgraph.types import interrupt

from supplymind.approvals.schemas import ApprovalDecision

from supplymind.audit.audit_service import create_audit_event


def human_approval_node(state, config):

    print("\n[HUMAN APPROVAL] Starting approval process...")

    purchase_order = state.get("purchase_order_draft")

    validation = state.get("policy_validation", {})

    # --------------------------------------------------
    # 1. CHECK PURCHASE ORDER
    # --------------------------------------------------

    if not purchase_order:

        return {
            "approval_status": "FAILED",
            "errors": [
                "No purchase order found for approval."
            ]
        }

    # --------------------------------------------------
    # 2. POLICY VALIDATION GATE
    # --------------------------------------------------

    if validation.get("valid") is not True:

        return {
            "approval_status": "BLOCKED",
            "errors": [
                "Purchase order failed policy validation."
            ]
        }

    # --------------------------------------------------
    # 3. PREPARE APPROVAL REQUEST
    # --------------------------------------------------

    modification_count = state.get(
        "modification_count",
        0
    )

    approval_request = {

        "message": "Human procurement approval required.",

        "purchase_order": purchase_order,

        "policy_validation": validation,

        "modification_round": modification_count,

        "instructions": [
            "Review the purchase order.",
            "Check product quantities and costs.",
            "Check the supplier risk category.",
            "Choose APPROVE, REJECT, or MODIFY."
        ],

        "available_decisions": [
            "APPROVE",
            "REJECT",
            "MODIFY"
        ]
    }

    # --------------------------------------------------
    # 4. INTERRUPT WORKFLOW
    # --------------------------------------------------

    print("[HUMAN APPROVAL] Waiting for human decision...")

    human_response = interrupt(approval_request)

    # --------------------------------------------------
    # 5. VALIDATE HUMAN RESPONSE
    # --------------------------------------------------

    decision = ApprovalDecision.model_validate(
        human_response
    )

    thread_id = config["configurable"]["thread_id"]

    purchase_order_id = purchase_order["purchase_order_id"]

    # --------------------------------------------------
    # 6. APPROVE DECISION + AUDIT EVENT
    # --------------------------------------------------

    if decision.decision == "APPROVE":

        create_audit_event(

            thread_id=thread_id,

            purchase_order_id=purchase_order_id,

            event_type="APPROVED",

            actor=decision.reviewer,

            description=(
                "Purchase order approved by human reviewer."
            ),

            details={

                "approved_amount": purchase_order["total_amount"],

                "currency": purchase_order.get("currency", "INR"),

                "reviewer": decision.reviewer,

                "comments": decision.comments,

                "modification_round": modification_count
            }
        )

        print(
            "[AUDIT] APPROVED event recorded successfully."
        )

        print(
            "[HUMAN APPROVAL] Purchase order approved."
        )

        return {

            "approval_decision": decision.model_dump(),

            "approval_status": "APPROVED"
        }

    # --------------------------------------------------
    # 7. REJECT DECISION + AUDIT EVENT
    # --------------------------------------------------

    elif decision.decision == "REJECT":

        create_audit_event(

            thread_id=thread_id,

            purchase_order_id=purchase_order_id,

            event_type="REJECTED",

            actor=decision.reviewer,

            description=(
                "Purchase order rejected by human reviewer."
            ),

            details={

                "reviewer": decision.reviewer,

                "comments": decision.comments,

                "rejected_amount": purchase_order["total_amount"],

                "modification_round": modification_count
            }
        )

        print(
            "[AUDIT] REJECTED event recorded successfully."
        )

        print(
            "[HUMAN APPROVAL] Purchase order rejected."
        )

        return {

            "approval_decision": decision.model_dump(),

            "approval_status": "REJECTED"
        }

    # --------------------------------------------------
    # 8. MODIFY DECISION
    # --------------------------------------------------

    elif decision.decision == "MODIFY":

        print(
            "[HUMAN APPROVAL] Modification requested."
        )

        return {

            "approval_decision": decision.model_dump(),

            "approval_status": "MODIFICATION_REQUIRED"
        }