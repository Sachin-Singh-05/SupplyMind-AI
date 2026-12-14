from supplymind.approvals.schemas import PurchaseOrderDraft

from supplymind.audit.audit_service import create_audit_event

from supplymind.models.procurement_policy import (
    validate_purchase_order
)

from supplymind.audit.audit_service import create_audit_event


def revalidate_purchase_order_node(state, config):

    print("\n[REVALIDATION] Starting purchase order revalidation...")

    purchase_order_data = state.get(
        "purchase_order_draft"
    )

    # --------------------------------------------------
    # 1. CHECK PURCHASE ORDER
    # --------------------------------------------------

    if not purchase_order_data:

        return {

            "approval_status": "BLOCKED",

            "policy_validation": {
                "valid": False,
                "errors": [
                    "Modified purchase order is missing."
                ],
                "warnings": []
            }
        }

    # --------------------------------------------------
    # 2. VALIDATE PURCHASE ORDER SCHEMA
    # --------------------------------------------------

    try:

        purchase_order = PurchaseOrderDraft.model_validate(
            purchase_order_data
        )

    except Exception as exc:

        return {

            "approval_status": "BLOCKED",

            "policy_validation": {
                "valid": False,
                "errors": [
                    f"Purchase order schema validation failed: {exc}"
                ],
                "warnings": []
            },

            "errors": [
                "Purchase order schema validation failed."
            ]
        }

    # --------------------------------------------------
    # 3. RUN BUSINESS POLICY VALIDATION
    # --------------------------------------------------

    validation = validate_purchase_order(
        purchase_order
    )

    # --------------------------------------------------
    # 4. GET WORKFLOW IDENTIFIERS
    # --------------------------------------------------

    thread_id = config["configurable"]["thread_id"]

    purchase_order_id = purchase_order.purchase_order_id

    # --------------------------------------------------
    # 5. RECORD REVALIDATED AUDIT EVENT
    # --------------------------------------------------

    if validation.get("valid") is True:

        create_audit_event(

            thread_id=thread_id,

            purchase_order_id=purchase_order_id,

            event_type="REVALIDATED",

            actor="system",

            description=(
                "Modified purchase order passed policy revalidation."
            ),

            details={

                "validated_amount": validation.get(
                    "validated_amount",
                    purchase_order.total_amount
                ),

                "budget_remaining": validation.get(
                    "budget_remaining"
                ),

                "modification_round": state.get(
                    "modification_count",
                    0
                ),

                "warnings": validation.get(
                    "warnings",
                    []
                )
            }
        )

        print(
            "[AUDIT] REVALIDATED event recorded successfully."
        )

        print(
            "[REVALIDATION] Purchase order passed policy validation."
        )

        # --------------------------------------------------
        # 6. UPDATE WORKFLOW STATE - SUCCESS
        # --------------------------------------------------

        return {

            "policy_validation": validation,

            "approval_status": "PENDING_APPROVAL",

            "warnings": [
                "Modified purchase order passed policy "
                "validation and requires fresh human approval."
            ]
        }

    # --------------------------------------------------
    # 7. RECORD BLOCKED AUDIT EVENT
    # --------------------------------------------------

    create_audit_event(

        thread_id=thread_id,

        purchase_order_id=purchase_order_id,

        event_type="BLOCKED",

        actor="system",

        description=(
            "Modified purchase order failed policy revalidation."
        ),

        details={

            "errors": validation.get(
                "errors",
                []
            ),

            "warnings": validation.get(
                "warnings",
                []
            ),

            "modification_round": state.get(
                "modification_count",
                0
            ),

            "attempted_amount": purchase_order.total_amount
        }
    )

    print(
        "[AUDIT] BLOCKED event recorded successfully."
    )

    print(
        "[REVALIDATION] Purchase order blocked by policy validation."
    )

    # --------------------------------------------------
    # 8. UPDATE WORKFLOW STATE - FAILURE
    # --------------------------------------------------

    return {

        "policy_validation": validation,

        "approval_status": "BLOCKED",

        "errors": [
            "Modified purchase order failed policy revalidation."
        ]
    }