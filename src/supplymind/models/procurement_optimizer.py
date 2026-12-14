from decimal import Decimal, ROUND_HALF_UP, ROUND_CEILING
from ortools.sat.python import cp_model


# ============================================================
# CONFIGURATION
# ============================================================

PRIORITY_WEIGHTS = {
    "CRITICAL": 5,
    "REORDER_REQUIRED": 2,
    "HEALTHY": 1,
    "UNKNOWN": 1,
}

DEFAULT_MIN_FULFILLMENT_RATIO = 0.20

SOLVER_TIME_LIMIT = 15

FULFILLMENT_SCALE = 1_000_000


# ============================================================
# CURRENCY UTILITIES
# ============================================================

def to_paise(value):
    """
    Convert INR to integer paise.

    Decimal conversion avoids floating-point currency errors.
    """

    amount = Decimal(str(value))

    if amount < 0:
        raise ValueError("Currency amount cannot be negative.")

    return int(
        (amount * Decimal("100")).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def to_inr(value):
    """
    Convert paise back to INR.
    """

    return round(value / 100, 2)


# ============================================================
# INPUT NORMALIZATION
# ============================================================

def normalize_products(products):

    normalized = []

    seen_product_ids = set()

    for product in products:

        product_id = str(product.get("product_id", "")).strip()

        if not product_id:
            raise ValueError("Every product must have a product_id.")

        if product_id in seen_product_ids:
            raise ValueError(
                f"Duplicate product_id detected: {product_id}"
            )

        seen_product_ids.add(product_id)

        product_name = product.get(
            "product_name",
            product_id
        )

        supplier_id = product.get("supplier_id")

        quantity = product.get(
            "recommended_quantity",
            product.get("recommended_order_quantity")
        )

        unit_cost = product.get("unit_cost")

        if quantity is None:
            raise ValueError(
                f"Missing recommended quantity for {product_id}"
            )

        if unit_cost is None:
            raise ValueError(
                f"Missing unit cost for {product_id}"
            )

        quantity_decimal = Decimal(str(quantity))

        if quantity_decimal <= 0:
            raise ValueError(
                f"Invalid recommended quantity for {product_id}"
            )

        if quantity_decimal != quantity_decimal.to_integral_value():
            raise ValueError(
                f"Recommended quantity must be an integer for {product_id}"
            )

        demand = int(quantity_decimal)

        cost_paise = to_paise(unit_cost)

        if cost_paise <= 0:
            raise ValueError(
                f"Unit cost must be greater than zero for {product_id}"
            )

        inventory_status = str(
            product.get("inventory_status", "UNKNOWN")
        ).strip().upper()

        priority_weight = PRIORITY_WEIGHTS.get(
            inventory_status,
            PRIORITY_WEIGHTS["UNKNOWN"]
        )

        normalized.append({
            "product_id": product_id,
            "product_name": product_name,
            "supplier_id": supplier_id,
            "inventory_status": inventory_status,
            "priority_weight": priority_weight,
            "demand": demand,
            "unit_cost_paise": cost_paise,
        })

    return normalized


# ============================================================
# MAIN OPTIMIZATION ENGINE
# ============================================================

def optimize_procurement(
    products,
    budget=50000,
    min_fulfillment_ratio=DEFAULT_MIN_FULFILLMENT_RATIO,
    time_limit_seconds=SOLVER_TIME_LIMIT,
):

    print("\n[PROCUREMENT OPTIMIZER] Starting optimization...")

    if not products:

        return {
            "status": "NO_PRODUCTS",
            "message": "No procurement products supplied.",
            "recommendations": [],
            "unfulfilled_products": [],
        }

    ratio = Decimal(str(min_fulfillment_ratio))

    if ratio <= 0 or ratio > 1:
        raise ValueError(
            "min_fulfillment_ratio must be greater than 0 and at most 1."
        )

    budget_paise = to_paise(budget)

    normalized_products = normalize_products(products)

    model = cp_model.CpModel()

    # --------------------------------------------------------
    # DECISION VARIABLES
    # --------------------------------------------------------

    quantities = {}

    selected = {}

    minimum_quantities = {}

    for index, product in enumerate(normalized_products):

        demand = product["demand"]

        minimum_quantity = int(
            (Decimal(demand) * ratio).to_integral_value(
                rounding=ROUND_CEILING
            )
        )

        minimum_quantity = max(1, minimum_quantity)

        minimum_quantities[index] = minimum_quantity

        quantities[index] = model.NewIntVar(
            0,
            demand,
            f"quantity_{index}"
        )

        selected[index] = model.NewBoolVar(
            f"selected_{index}"
        )

        # A product cannot receive more than its demand.
        model.Add(
            quantities[index] <= demand * selected[index]
        )

        # A selected product must receive its minimum allocation.
        model.Add(
            quantities[index] >= minimum_quantity * selected[index]
        )

    # --------------------------------------------------------
    # BUDGET CONSTRAINT
    # --------------------------------------------------------

    model.Add(
        sum(
            quantities[i] *
            normalized_products[i]["unit_cost_paise"]

            for i in range(len(normalized_products))
        ) <= budget_paise
    )

    # --------------------------------------------------------
    # PRIORITY-WEIGHTED FULFILLMENT OBJECTIVE
    # --------------------------------------------------------

    objective_terms = []

    for index, product in enumerate(normalized_products):

        demand = product["demand"]

        priority = product["priority_weight"]

        # Integer approximation of:
        #
        # priority * quantity / demand
        #
        coefficient = max(
            1,
            (priority * FULFILLMENT_SCALE) // demand
        )

        objective_terms.append(
            quantities[index] * coefficient
        )

    model.Maximize(
        sum(objective_terms)
    )

    # --------------------------------------------------------
    # SOLVER
    # --------------------------------------------------------

    solver = cp_model.CpSolver()

    solver.parameters.max_time_in_seconds = float(
        time_limit_seconds
    )

    solver.parameters.num_search_workers = 8

    status = solver.Solve(model)

    status_mapping = {
        cp_model.OPTIMAL: "OPTIMAL",
        cp_model.FEASIBLE: "FEASIBLE",
        cp_model.INFEASIBLE: "INFEASIBLE",
        cp_model.MODEL_INVALID: "MODEL_INVALID",
        cp_model.UNKNOWN: "UNKNOWN",
    }

    optimization_status = status_mapping.get(
        status,
        "UNKNOWN"
    )

    if status not in (
        cp_model.OPTIMAL,
        cp_model.FEASIBLE
    ):

        return {
            "status": optimization_status,
            "budget": float(budget),
            "recommendations": [],
            "unfulfilled_products": [],
            "message": "No feasible procurement allocation was returned.",
        }

    # --------------------------------------------------------
    # EXTRACT SOLUTION
    # --------------------------------------------------------

    recommendations = []

    unfulfilled_products = []

    total_cost_paise = 0

    total_units = 0

    requested_units = 0

    fully_fulfilled = 0

    partially_fulfilled = 0

    not_selected = 0

    critical_selected = 0

    critical_fully_fulfilled = 0

    critical_partially_fulfilled = 0

    critical_not_selected = 0

    critical_remaining_shortage = 0

    supplier_summary = {}

    for index, product in enumerate(normalized_products):

        purchased_quantity = solver.Value(
            quantities[index]
        )

        demand = product["demand"]

        remaining_shortage = demand - purchased_quantity

        is_critical = (
            product["inventory_status"] == "CRITICAL"
        )

        estimated_cost_paise = (
            purchased_quantity *
            product["unit_cost_paise"]
        )

        fulfillment_percentage = round(
            (purchased_quantity / demand) * 100,
            2
        )

        if purchased_quantity == 0:

            not_selected += 1

            if is_critical:
                critical_not_selected += 1

        elif purchased_quantity == demand:

            fully_fulfilled += 1

            if is_critical:
                critical_selected += 1
                critical_fully_fulfilled += 1

        else:

            partially_fulfilled += 1

            if is_critical:
                critical_selected += 1
                critical_partially_fulfilled += 1

        if is_critical:
            critical_remaining_shortage += remaining_shortage

        total_cost_paise += estimated_cost_paise

        total_units += purchased_quantity

        requested_units += demand

        recommendation = {
            "product_id": product["product_id"],
            "product_name": product["product_name"],
            "supplier_id": product["supplier_id"],
            "inventory_status": product["inventory_status"],
            "priority_weight": product["priority_weight"],
            "recommended_quantity": purchased_quantity,
            "original_recommended_quantity": demand,
            "minimum_order_quantity": minimum_quantities[index],
            "remaining_shortage": remaining_shortage,
            "fulfillment_percentage": fulfillment_percentage,
            "unit_cost": to_inr(
                product["unit_cost_paise"]
            ),
            "estimated_cost": to_inr(
                estimated_cost_paise
            ),
        }

        if purchased_quantity > 0:

            recommendations.append(recommendation)

            supplier_id = str(
                product["supplier_id"] or "UNASSIGNED"
            )

            if supplier_id not in supplier_summary:

                supplier_summary[supplier_id] = {
                    "supplier_id": supplier_id,
                    "products_selected": 0,
                    "total_units": 0,
                    "estimated_cost": 0,
                }

            supplier_summary[supplier_id][
                "products_selected"
            ] += 1

            supplier_summary[supplier_id][
                "total_units"
            ] += purchased_quantity

            supplier_summary[supplier_id][
                "estimated_cost"
            ] += estimated_cost_paise

        if remaining_shortage > 0:

            unfulfilled_products.append({
                "product_id": product["product_id"],
                "product_name": product["product_name"],
                "inventory_status": product["inventory_status"],
                "requested_quantity": demand,
                "purchased_quantity": purchased_quantity,
                "remaining_shortage": remaining_shortage,
            })

    # --------------------------------------------------------
    # SORT RECOMMENDATIONS
    # --------------------------------------------------------

    recommendations.sort(
        key=lambda item: (
            -item["priority_weight"],
            -item["fulfillment_percentage"],
            item["estimated_cost"],
        )
    )

    # --------------------------------------------------------
    # SUPPLIER SUMMARY
    # --------------------------------------------------------

    formatted_supplier_summary = []

    for supplier in supplier_summary.values():

        supplier["estimated_cost"] = to_inr(
            supplier["estimated_cost"]
        )

        formatted_supplier_summary.append(supplier)

    formatted_supplier_summary.sort(
        key=lambda item: -item["estimated_cost"]
    )

    # --------------------------------------------------------
    # SUMMARY METRICS
    # --------------------------------------------------------

    selected_products = (
        fully_fulfilled + partially_fulfilled
    )

    products_with_remaining_shortage = len(
        unfulfilled_products
    )

    quantity_fulfillment_percentage = (
        round(
            (total_units / requested_units) * 100,
            2
        )
        if requested_units > 0
        else 0
    )

    product_coverage_percentage = (
        round(
            (selected_products / len(normalized_products)) * 100,
            2
        )
        if normalized_products
        else 0
    )

    result = {
        "status": optimization_status,

        "budget": float(budget),

        "total_estimated_cost": to_inr(
            total_cost_paise
        ),

        "remaining_budget": to_inr(
            budget_paise - total_cost_paise
        ),

        "total_units": total_units,

        "requested_units": requested_units,

        "total_products": len(normalized_products),

        "selected_products_count": selected_products,

        "fully_fulfilled_products_count": fully_fulfilled,

        "partially_fulfilled_products_count": partially_fulfilled,

        "not_selected_products_count": not_selected,

        "products_with_remaining_shortage_count": (
            products_with_remaining_shortage
        ),

        "product_coverage_percentage": (
            product_coverage_percentage
        ),

        "quantity_fulfillment_percentage": (
            quantity_fulfillment_percentage
        ),

        "critical_products_selected_count": critical_selected,

        "critical_products_fully_fulfilled_count": (
            critical_fully_fulfilled
        ),

        "critical_products_partially_fulfilled_count": (
            critical_partially_fulfilled
        ),

        "critical_products_not_selected_count": (
            critical_not_selected
        ),

        "critical_remaining_shortage_units": (
            critical_remaining_shortage
        ),

        "min_fulfillment_ratio": float(ratio),

        "recommendations": recommendations,

        "unfulfilled_products": unfulfilled_products,

        "supplier_summary": formatted_supplier_summary,

        "solver_objective_value": solver.ObjectiveValue(),

        "solver_best_bound": solver.BestObjectiveBound(),
    }

    print("\n[PROCUREMENT OPTIMIZER] Optimization completed.")

    print("Status:", optimization_status)

    print("Total Cost:", result["total_estimated_cost"])

    print("Selected Products:", selected_products)

    print("Fully Fulfilled:", fully_fulfilled)

    print("Partially Fulfilled:", partially_fulfilled)

    print("Not Selected:", not_selected)

    print(
        "Quantity Fulfillment:",
        quantity_fulfillment_percentage,
        "%"
    )

    return result