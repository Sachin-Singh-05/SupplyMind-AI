from supplymind.approvals.schemas import (
    PurchaseOrderDraft,
    PurchaseOrderLine
)

from supplymind.models.procurement_policy import (
    validate_purchase_order
)


def create_purchase_order():

    return PurchaseOrderDraft(

        purchase_order_id="PO-TEST-001",

        supplier_id="SUP-001",

        supplier_name="Test Supplier",

        lines=[
            PurchaseOrderLine(
                product_id="PROD-001",
                product_name="Test Product",
                quantity=100,
                unit_cost=200,
                line_total=20000
            )
        ],

        subtotal=20000,

        total_amount=20000,

        budget_limit=50000,

        supplier_risk_category="LOW_RISK",

        status="PENDING_APPROVAL"
    )


def test_valid_purchase_order():

    po = create_purchase_order()

    result = validate_purchase_order(po)

    assert result["valid"] is True

    assert result["errors"] == []

    assert result["budget_remaining"] == 30000


def test_budget_violation():

    po = create_purchase_order()

    po.total_amount = 60000

    po.subtotal = 60000

    result = validate_purchase_order(po)

    assert result["valid"] is False

    assert any(
        "budget" in error.lower()
        for error in result["errors"]
    )


def test_high_risk_supplier_warning():

    po = create_purchase_order()

    po.supplier_risk_category = "HIGH_RISK"

    result = validate_purchase_order(po)

    assert result["valid"] is True

    assert len(result["warnings"]) == 1