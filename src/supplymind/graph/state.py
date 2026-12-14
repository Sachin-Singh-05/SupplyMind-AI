from typing import TypedDict, Any, Annotated

import operator


class SupplyChainState(TypedDict, total=False):

    # User request
    user_query: str

    # Supervisor
    selected_agents: list[str]

    supervisor_reasoning: str

    # Specialized agent outputs
    demand_analysis: dict[str, Any]

    inventory_analysis: dict[str, Any]

    supplier_analysis: dict[str, Any]

    risk_analysis: dict[str, Any]

    procurement_analysis: dict[str, Any]

    procurement_products: list[dict]

    procurement_budget: int
    # Human approval fields

    purchase_order_draft: dict

    policy_validation: dict

    approval_decision: dict

    approval_status: str

    execution_result: dict

    modification_count: int

    # Final report
    final_response: str

    # Execution errors
    errors: Annotated[list[str], operator.add]

    warnings: Annotated[list[str], operator.add]

    # Execution status
    execution_status: str