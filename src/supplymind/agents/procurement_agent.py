from uuid import uuid4
from datetime import datetime, timezone
import json

from supplymind.llm import get_llm

from supplymind.models.procurement_optimizer import (
    optimize_procurement
)

from supplymind.approvals.schemas import (
    PurchaseOrderDraft,
    PurchaseOrderLine
)

from supplymind.models.procurement_policy import (
    validate_purchase_order
)


# ============================================================
# 1. GENERATE PURCHASE ORDER DRAFT
# ============================================================

def generate_purchase_order(
    recommendations: list[dict],
    budget: int
):

    if not recommendations:
        return None

    # --------------------------------------------------------
    # GROUP RECOMMENDATIONS BY SUPPLIER
    # --------------------------------------------------------

    supplier_groups = {}

    for item in recommendations:

        supplier_id = item["supplier_id"]

        supplier_groups.setdefault(
            supplier_id,
            []
        ).append(item)

    # --------------------------------------------------------
    # SELECT SUPPLIER WITH HIGHEST PROCUREMENT VALUE
    # --------------------------------------------------------
    # Current workflow supports one PO per execution.

    selected_supplier = max(

        supplier_groups,

        key=lambda supplier_id: sum(
            item["estimated_cost"]
            for item in supplier_groups[supplier_id]
        )

    )

    selected_products = supplier_groups[selected_supplier]

    # --------------------------------------------------------
    # BUILD PURCHASE ORDER LINES
    # --------------------------------------------------------

    lines = []

    for item in selected_products:

        quantity = item["recommended_quantity"]

        unit_cost = item["unit_cost"]

        line_total = round(
            quantity * unit_cost,
            2
        )

        lines.append(

            PurchaseOrderLine(

                product_id=item["product_id"],

                product_name=item["product_name"],

                quantity=quantity,

                unit_cost=unit_cost,

                line_total=line_total

            )

        )

    subtotal = round(
        sum(line.line_total for line in lines),
        2
    )

    # --------------------------------------------------------
    # CREATE PURCHASE ORDER
    # --------------------------------------------------------

    purchase_order = PurchaseOrderDraft(

        purchase_order_id=f"PO-{uuid4().hex[:10].upper()}",

        supplier_id=selected_supplier,

        # Replace with the actual supplier master name
        # when supplier master enrichment is implemented.
        supplier_name=f"Supplier ID {selected_supplier}",

        lines=lines,

        currency="INR",

        subtotal=subtotal,

        total_amount=subtotal,

        budget_limit=budget,

        supplier_risk_category="UNKNOWN",

        source="SYNTHETIC_DATA",

        status="DRAFT",

        created_at=datetime.now(timezone.utc)

    )

    return purchase_order


# ============================================================
# 2. RUN PROCUREMENT AGENT
# ============================================================

def run_procurement_agent(

    inventory_analysis: dict,

    supplier_analysis: dict,

    risk_analysis: dict,

    products: list[dict],

    budget: int = 50000

) -> dict:

    print("\n[PROCUREMENT AGENT] Starting optimization...")

    # --------------------------------------------------------
    # STEP 1: RUN OR-TOOLS
    # --------------------------------------------------------

    optimization_result = optimize_procurement(

        products=products,

        budget=budget

    )

    if optimization_result.get("status") not in [
        "OPTIMAL",
        "FEASIBLE"
    ]:

        return {

            "status": optimization_result.get(
                "status",
                "FAILED"
            ),

            "optimization_result": optimization_result,

            "purchase_order_draft": {},

            "policy_validation": {

                "valid": False,

                "errors": [
                    "Procurement optimization did not produce a feasible solution."
                ],

                "warnings": []

            }

        }

    recommendations = optimization_result.get(
        "recommendations",
        []
    )

    if not recommendations:

        return {

            "status": "NO_PURCHASE_REQUIRED",

            "optimization_result": optimization_result,

            "purchase_order_draft": {},

            "policy_validation": {

                "valid": False,

                "errors": [
                    "Optimizer did not allocate any procurement quantities."
                ],

                "warnings": []

            }

        }

    # --------------------------------------------------------
    # STEP 2: GENERATE PURCHASE ORDER
    # --------------------------------------------------------

    purchase_order = generate_purchase_order(

        recommendations=recommendations,

        budget=budget

    )

    if purchase_order is None:

        return {

            "status": "PO_GENERATION_FAILED",

            "optimization_result": optimization_result,

            "purchase_order_draft": {},

            "policy_validation": {

                "valid": False,

                "errors": ["Purchase order could not be generated."],

                "warnings": []

            }

        }

    # --------------------------------------------------------
    # STEP 3: POLICY VALIDATION
    # --------------------------------------------------------

    validation = validate_purchase_order(
        purchase_order
    )

    if not validation.get("valid"):

        return {

            "status": "POLICY_VALIDATION_FAILED",

            "optimization_result": optimization_result,

            "purchase_order_draft": (
                purchase_order.model_dump(mode="json")
            ),

            "policy_validation": validation

        }

    # --------------------------------------------------------
    # STEP 4: UPDATE PO STATUS
    # --------------------------------------------------------

    purchase_order = purchase_order.model_copy(

        update={
            "status": "PENDING_APPROVAL"
        }

    )

    # --------------------------------------------------------
    # STEP 5: PREPARE DEFERRED SUPPLIER RECOMMENDATIONS
    # --------------------------------------------------------

    deferred_recommendations = [

        item

        for item in recommendations

        if item["supplier_id"] != purchase_order.supplier_id

    ]

    # --------------------------------------------------------
    # STEP 6: GENERATE LLM EXPLANATION
    # --------------------------------------------------------

    procurement_recommendation = (
        "LLM explanation unavailable. "
        "Deterministic optimization and policy validation completed."
    )

    try:

        llm = get_llm()

        compact_context = {

            "optimization": optimization_result,

            "selected_supplier": purchase_order.supplier_id,

            "purchase_order_amount": purchase_order.total_amount,

            "deferred_supplier_recommendations": len(
                deferred_recommendations
            )

        }

        prompt = f"""
You are SupplyMind's Procurement Intelligence Agent.

Explain the following verified procurement results:

{json.dumps(compact_context, indent=2, default=str)}

Explain:

1. Why the selected procurement recommendations matter.
2. The purchase order amount and budget utilization.
3. Remaining budget.
4. Why other supplier recommendations are deferred.
5. Recommended next actions.

Rules:
- Do not modify calculated quantities or costs.
- Do not invent supplier names.
- Do not claim the PO has been approved or executed.
- Clearly state that this is a synthetic demonstration dataset.
"""

        response = llm.invoke(prompt)

        procurement_recommendation = response.content

    except Exception as error:

        print(
            "[PROCUREMENT AGENT] LLM explanation unavailable:",
            str(error)
        )

    # --------------------------------------------------------
    # STEP 7: RETURN COMPLETE RESULT
    # --------------------------------------------------------

    return {

        "status": "SUCCESS",

        "optimization_result": optimization_result,

        "procurement_recommendation": procurement_recommendation,

        "purchase_order_draft": (
            purchase_order.model_dump(mode="json")
        ),

        "policy_validation": validation,

        "deferred_recommendations": deferred_recommendations

    }