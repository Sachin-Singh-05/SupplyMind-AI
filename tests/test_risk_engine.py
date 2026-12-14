from supplymind.models.risk_engine import (
    calculate_product_risk,
)


def test_critical_risk():

    result = calculate_product_risk(
        demand_growth=35,
        inventory_status="CRITICAL",
        supplier_score=40,
        lead_time=35,
    )

    assert result["risk_severity"] == "CRITICAL"
    assert result["risk_score"] >= 75


def test_low_risk():

    result = calculate_product_risk(
        demand_growth=0,
        inventory_status="HEALTHY",
        supplier_score=95,
        lead_time=5,
    )

    assert result["risk_severity"] == "LOW"