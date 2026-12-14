from supplymind.models.procurement_optimizer import (
    optimize_procurement,
)


def test_procurement_budget_constraint():

    products = [
        {
            "product_id": "P001",
            "recommended_quantity": 100,
            "unit_cost": 100,
        },
        {
            "product_id": "P002",
            "recommended_quantity": 150,
            "unit_cost": 200,
        },
        {
            "product_id": "P003",
            "recommended_quantity": 80,
            "unit_cost": 150,
        },
    ]

    result = optimize_procurement(
        products=products,
        budget=10000,
    )

    assert result["status"] in ["OPTIMAL", "FEASIBLE"]

    assert result["total_estimated_cost"] <= 10000