from supplymind.approvals.schemas import PurchaseOrderDraft


def validate_purchase_order(
    purchase_order: PurchaseOrderDraft
) -> dict:

    errors = []
    warnings = []

    # 1. Check that purchase order contains products
    if not purchase_order.lines:
        errors.append(
            "Purchase order must contain at least one product."
        )

    # 2. Validate line totals
    calculated_subtotal = 0

    for line in purchase_order.lines:

        expected_total = line.quantity * line.unit_cost

        if abs(expected_total - line.line_total) > 0.01:

            errors.append(
                f"Incorrect line total for product {line.product_id}"
            )

        calculated_subtotal += expected_total

    # 3. Validate subtotal
    if abs(calculated_subtotal - purchase_order.subtotal) > 0.01:

        errors.append(
            "Purchase order subtotal does not match line totals."
        )

    # 4. Validate final amount
    if abs(
        purchase_order.subtotal - purchase_order.total_amount
    ) > 0.01:

        errors.append(
            "Purchase order total amount is inconsistent."
        )

    # 5. Check procurement budget
    if purchase_order.total_amount > purchase_order.budget_limit:

        errors.append(
            "Purchase order exceeds the approved procurement budget."
        )

    # 6. Supplier risk warning
    if purchase_order.supplier_risk_category == "HIGH_RISK":

        warnings.append(
            "Selected supplier has a HIGH_RISK classification."
        )

    # 7. Supplier information validation
    if not purchase_order.supplier_id:

        errors.append(
            "Supplier ID is missing."
        )

    # Final validation result
    return {

        "valid": len(errors) == 0,

        "errors": errors,

        "warnings": warnings,

        "validated_amount": purchase_order.total_amount,

        "budget_remaining": (
            purchase_order.budget_limit
            - purchase_order.total_amount
        )

    }