import json

from supplymind.llm import get_llm


# ============================================================
# 1. PREPARE COMPACT RISK CONTEXT
# ============================================================

def prepare_risk_context(state):

    demand = state.get("demand_analysis", {}) or {}

    inventory = state.get("inventory_analysis", {}) or {}

    supplier = state.get("supplier_analysis", {}) or {}

    risk_context = {

        "demand_summary": {

            "status": demand.get("status", "UNKNOWN"),

            "summary": demand.get("summary", "Unavailable"),

            "demand_growth_percentage": demand.get(
                "demand_growth_percentage"
            )

        },

        "inventory_summary": {

            "critical_products": inventory.get(
                "critical_products", 0
            ),

            "products_requiring_replenishment": inventory.get(
                "products_requiring_replenishment", 0
            )

        },

        "supplier_summary": {

            "total_suppliers": supplier.get(
                "total_suppliers", 0
            ),

            "average_supplier_score": supplier.get(
                "average_supplier_score", 0
            ),

            "high_risk_suppliers": supplier.get(
                "high_risk_suppliers", 0
            ),

            "moderate_risk_suppliers": supplier.get(
                "moderate_risk_suppliers", 0
            )

        }

    }

    return risk_context


# ============================================================
# 2. RISK AGENT
# ============================================================

def run_risk_agent(state):

    print("\n[RISK AGENT] Preparing risk assessment...")

    # --------------------------------------------------------
    # PREPARE CONTEXT
    # --------------------------------------------------------

    risk_context = prepare_risk_context(state)

    # --------------------------------------------------------
    # INITIALIZE LLM
    # --------------------------------------------------------

    llm = get_llm()

    # --------------------------------------------------------
    # BUILD COMPACT PROMPT
    # --------------------------------------------------------

    prompt = f"""
You are SupplyMind's Supply Chain Risk Intelligence Agent.

Analyze the following verified supply chain findings:

{json.dumps(risk_context, indent=2)}

Your responsibilities:

1. Identify demand-related risks.
2. Identify inventory shortage risks.
3. Identify supplier reliability risks.
4. Explain the overall supply chain risk exposure.
5. Recommend practical mitigation strategies.

Rules:

- Use only the supplied information.
- Do not invent products, suppliers, quantities or financial values.
- Clearly identify unavailable information.
- Do not present assumptions as verified facts.
- Prioritize critical inventory and supplier risks.
- Keep the assessment concise and actionable.

Structure your response using:

DEMAND RISKS:
INVENTORY RISKS:
SUPPLIER RISKS:
OVERALL RISK ASSESSMENT:
RECOMMENDED MITIGATIONS:
"""

    # --------------------------------------------------------
    # INVOKE LLM
    # --------------------------------------------------------

    response = llm.invoke(prompt)

    # --------------------------------------------------------
    # RETURN RESULT
    # --------------------------------------------------------

    return {

        "status": "SUCCESS",

        "risk_assessment": response.content,

        "risk_context": risk_context

    }