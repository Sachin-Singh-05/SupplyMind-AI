from supplymind.approvals.schemas import PurchaseOrderDraft
from supplymind.audit.audit_service import create_audit_event


MAX_MODIFICATION_ROUNDS = 3


def apply_modifications_node(state, config):

    print("\n[MODIFICATION] Applying purchase order modifications...")

    purchase_order_data = state.get(
        "purchase_order_draft"
    )

    approval_decision = state.get(
        "approval_decision"
    )

    modification_count = state.get(
        "modification_count",
        0
    )

    # --------------------------------------------------
    # 1. CHECK MODIFICATION LIMIT
    # --------------------------------------------------

    if modification_count >= MAX_MODIFICATION_ROUNDS:

        return {

            "approval_status": "BLOCKED",

            "errors": [
                "Maximum modification attempts exceeded."
            ]
        }

    # --------------------------------------------------
    # 2. CHECK APPROVAL DECISION
    # --------------------------------------------------

    if not approval_decision:

        return {

            "approval_status": "FAILED",

            "errors": [
                "Missing approval decision."
            ]
        }

    if approval_decision.get("decision") != "MODIFY":

        return {

            "approval_status": "FAILED",

            "errors": [
                "Invalid modification request."
            ]
        }

    modified_quantities = approval_decision.get(
        "modified_quantities",
        {}
    )

    if not modified_quantities:

        return {

            "approval_status": "FAILED",

            "errors": [
                "No quantity modifications provided."
            ]
        }

    # --------------------------------------------------
    # 3. VALIDATE EXISTING PURCHASE ORDER
    # --------------------------------------------------

    try:

        purchase_order = PurchaseOrderDraft.model_validate(
            purchase_order_data
        )

    except Exception as error:

        return {

            "approval_status": "FAILED",

            "errors": [
                f"Invalid purchase order: {str(error)}"
            ]
        }

    # --------------------------------------------------
    # 4. CAPTURE ORIGINAL QUANTITIES
    # --------------------------------------------------

    original_quantities = {

        line.product_id: line.quantity

        for line in purchase_order.lines
    }

    # --------------------------------------------------
    # 5. APPLY QUANTITY MODIFICATIONS
    # --------------------------------------------------

    existing_product_ids = set(
        original_quantities.keys()
    )

    unknown_products = (
        set(modified_quantities.keys())
        - existing_product_ids
    )

    if unknown_products:

        return {

            "approval_status": "FAILED",

            "errors": [
                f"Unknown products in modification request: "
                f"{sorted(unknown_products)}"
            ]
        }

    updated_lines = []

    for line in purchase_order.lines:

        new_quantity = modified_quantities.get(
            line.product_id,
            line.quantity
        )

        new_line_total = (
            new_quantity * line.unit_cost
        )

        updated_line = line.model_copy(
            update={
                "quantity": new_quantity,
                "line_total": new_line_total
            }
        )

        updated_lines.append(
            updated_line
        )

    # --------------------------------------------------
    # 6. RECALCULATE TOTALS
    # --------------------------------------------------

    new_subtotal = sum(
        line.line_total
        for line in updated_lines
    )

    updated_purchase_order = purchase_order.model_copy(
        update={
            "lines": updated_lines,
            "subtotal": new_subtotal,
            "total_amount": new_subtotal,
            "status": "PENDING_APPROVAL"
        }
    )

    # --------------------------------------------------
    # 7. REVALIDATE PYDANTIC MODEL
    # --------------------------------------------------

    try:

        updated_purchase_order = PurchaseOrderDraft.model_validate(
            updated_purchase_order.model_dump()
        )

    except Exception as error:

        return {

            "approval_status": "FAILED",

            "errors": [
                f"Modified purchase order validation failed: {str(error)}"
            ]
        }

    # --------------------------------------------------
    # 8. PREPARE MODIFICATION AUDIT DETAILS
    # --------------------------------------------------

    changes = {}

    for product_id, new_quantity in modified_quantities.items():

        changes[product_id] = {

            "old_quantity": original_quantities[product_id],

            "new_quantity": new_quantity
        }

    # --------------------------------------------------
    # 9. RECORD MODIFIED AUDIT EVENT
    # --------------------------------------------------

    thread_id = config["configurable"]["thread_id"]

    create_audit_event(

        thread_id=thread_id,

        purchase_order_id=purchase_order.purchase_order_id,

        event_type="MODIFIED",

        actor=approval_decision.get(
            "reviewer",
            "unknown_reviewer"
        ),

        description=(
            "Purchase order quantities modified by human reviewer."
        ),

        details={

            "quantity_changes": changes,

            "modification_round": modification_count + 1,

            "previous_total": purchase_order.total_amount,

            "updated_total": updated_purchase_order.total_amount
        }
    )

    print(
        "[AUDIT] MODIFIED event recorded successfully."
    )

    # --------------------------------------------------
    # 10. RETURN MODIFIED PURCHASE ORDER
    # --------------------------------------------------

    print(
        "[MODIFICATION] Purchase order modified successfully."
    )

    return {

        "purchase_order_draft": (
            updated_purchase_order.model_dump(
                mode="json"
            )
        ),

        "approval_status": "PENDING_REVALIDATION",

        "modification_count": modification_count + 1,

        "policy_validation": {},

        "approval_decision": None,

        "warnings": [
            "Purchase order modified by human reviewer. "
            "Policy revalidation is required."
        ]
    }