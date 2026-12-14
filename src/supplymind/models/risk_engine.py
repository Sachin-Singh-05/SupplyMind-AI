from typing import Any


def calculate_risk_severity(score: float) -> str:
    if score >= 75:
        return "CRITICAL"
    elif score >= 50:
        return "HIGH"
    elif score >= 25:
        return "MODERATE"
    return "LOW"


def calculate_product_risk(
    demand_growth: float,
    inventory_status: str,
    supplier_score: float,
    lead_time: float,
) -> dict[str, Any]:

    risk_components = {}

    # Demand risk
    if demand_growth >= 30:
        demand_risk = 100
    elif demand_growth >= 15:
        demand_risk = 70
    elif demand_growth >= 5:
        demand_risk = 40
    else:
        demand_risk = 15

    # Inventory risk
    inventory_mapping = {
        "CRITICAL": 100,
        "REORDER_REQUIRED": 65,
        "HEALTHY": 10,
    }

    inventory_risk = inventory_mapping.get(
        inventory_status.upper(), 30
    )

    # Supplier risk
    supplier_risk = max(
        0,
        min(100, 100 - float(supplier_score))
    )

    # Lead time risk
    if lead_time >= 30:
        lead_time_risk = 100
    elif lead_time >= 20:
        lead_time_risk = 75
    elif lead_time >= 10:
        lead_time_risk = 45
    else:
        lead_time_risk = 15

    risk_components["demand_risk"] = demand_risk
    risk_components["inventory_risk"] = inventory_risk
    risk_components["supplier_risk"] = supplier_risk
    risk_components["lead_time_risk"] = lead_time_risk

    # Weighted risk score
    overall_score = (
        demand_risk * 0.20
        + inventory_risk * 0.35
        + supplier_risk * 0.25
        + lead_time_risk * 0.20
    )

    severity = calculate_risk_severity(overall_score)

    return {
        "risk_score": round(overall_score, 2),
        "risk_severity": severity,
        "risk_components": risk_components,
    }