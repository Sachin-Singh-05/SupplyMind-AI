from supplymind.models.inventory import (
    calculate_safety_stock,
    calculate_reorder_point,
    calculate_eoq
)


def test_reorder_point():
    result = calculate_reorder_point(
        average_demand=20,
        average_lead_time=5,
        safety_stock=30
    )
    assert result == 130


def test_eoq():
    result = calculate_eoq(
        annual_demand=7300,
        ordering_cost=500,
        unit_cost=200,
        holding_cost_rate=0.25
    )
    assert result > 0


def test_safety_stock():
    result = calculate_safety_stock(
        average_demand=20,
        demand_std=4,
        average_lead_time=5,
        lead_time_std=1,
        service_level=0.95
    )
    assert result > 0


def test_zero_demand_eoq():
    result = calculate_eoq(annual_demand=0)
    assert result == 0