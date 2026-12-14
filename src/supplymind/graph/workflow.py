import json

from langchain_core.messages import SystemMessage, HumanMessage

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

# ============================================================
# LLM
# ============================================================

from supplymind.llm import get_llm

# ============================================================
# GRAPH STATE
# ============================================================

from supplymind.graph.state import SupplyChainState

# ============================================================
# SUPERVISOR
# ============================================================

from supplymind.graph.supervisor import supervisor_agent

# ============================================================
# SPECIALIZED AGENTS
# ============================================================

from supplymind.agents.demand_agent import demand_agent
from supplymind.agents.inventory_agent import inventory_agent
from supplymind.agents.supplier_agent import supplier_agent

# ============================================================
# ADVANCED AGENTS
# ============================================================

from supplymind.agents.risk_agent import run_risk_agent
from supplymind.agents.procurement_agent import run_procurement_agent

# ============================================================
# APPROVAL SYSTEM
# ============================================================

from supplymind.approvals.human_approval import (
    human_approval_node
)

from supplymind.approvals.approval_router import (
    route_after_approval,
    route_after_revalidation
)

# ============================================================
# PROCUREMENT EXECUTION
# ============================================================

from supplymind.approvals.execution import (
    execute_purchase_order_node,
    rejected_purchase_order_node,
    blocked_purchase_order_node
)

from supplymind.data.procurement_data import (
    build_procurement_products
)

# ============================================================
# MODIFICATION AND REVALIDATION
# ============================================================

from supplymind.approvals.modification import (
    apply_modifications_node
)

from supplymind.approvals.revalidation import (
    revalidate_purchase_order_node
)

from supplymind.audit.audit_service import create_audit_event

# ============================================================
# 1. RISK INTELLIGENCE NODE
# ============================================================

def risk_node(state: SupplyChainState):

    print(
        "\n[RISK AGENT] Starting cross-functional risk analysis..."
    )

    demand_analysis = state.get("demand_analysis", {})
    inventory_analysis = state.get("inventory_analysis", {})
    supplier_analysis = state.get("supplier_analysis", {})

    if not any([
        demand_analysis,
        inventory_analysis,
        supplier_analysis
    ]):

        return {

            "risk_analysis": {

                "status": "INPUT_REQUIRED",

                "message": (
                    "No upstream analytical findings available."
                )

            }

        }

    try:

        # Pass complete LangGraph state.
        result = run_risk_agent(state)

        print(
            "[RISK AGENT] Risk assessment completed."
        )

        return {

            "risk_analysis": result

        }

    except Exception as e:

        print(
            "[RISK AGENT] Error:", str(e)
        )

        return {

            "risk_analysis": {

                "status": "FAILED",

                "error": str(e)

            },

            "errors": [

                f"Risk Agent Error: {str(e)}"

            ]

        }


# ============================================================
# 2. PROCUREMENT INTELLIGENCE NODE
# ============================================================

def procurement_node(state: SupplyChainState, config):

    print("\n[PROCUREMENT AGENT] Starting procurement analysis...")

    try:

        # --------------------------------------------------
        # STEP 1: LOAD PROCUREMENT PRODUCTS
        # --------------------------------------------------

        products = state.get("procurement_products", [])

        if not products:

            print(
                "[PROCUREMENT AGENT] "
                "Loading products from inventory analysis..."
            )

            products = build_procurement_products()

        if not products:

            return {

                "procurement_analysis": {

                    "status": "INPUT_REQUIRED",

                    "message": (
                        "No products require procurement optimization."
                    )

                },

                "procurement_products": [],

                "warnings": [

                    "No procurement product records available."

                ],

                "approval_status": "BLOCKED"

            }

        print(
            f"[PROCUREMENT AGENT] "
            f"{len(products)} procurement products loaded."
        )

        # --------------------------------------------------
        # STEP 2: GET PROCUREMENT BUDGET
        # --------------------------------------------------

        budget = state.get(
            "procurement_budget",
            50000
        )

        # --------------------------------------------------
        # STEP 3: RUN PROCUREMENT AGENT
        # --------------------------------------------------

        result = run_procurement_agent(

            inventory_analysis=state.get(
                "inventory_analysis", {}
            ),

            supplier_analysis=state.get(
                "supplier_analysis", {}
            ),

            risk_analysis=state.get(
                "risk_analysis", {}
            ),

            products=products,

            budget=budget

        )

        print(
            "[PROCUREMENT AGENT] "
            "Procurement analysis completed."
        )

        # --------------------------------------------------
        # STEP 4: EXTRACT PURCHASE ORDER
        # --------------------------------------------------

        purchase_order = result.get(
            "purchase_order_draft", {}
        )

        validation = result.get(
            "policy_validation", {}
        )

        # --------------------------------------------------
        # STEP 5: RECORD PO_CREATED AUDIT EVENT
        # --------------------------------------------------

        if (
            purchase_order
            and validation.get("valid") is True
        ):

            thread_id = config["configurable"]["thread_id"]

            create_audit_event(

                thread_id=thread_id,

                purchase_order_id=(
                    purchase_order["purchase_order_id"]
                ),

                event_type="PO_CREATED",

                actor="procurement_agent",

                description=(
                    "Purchase order draft created successfully."
                ),

                details={

                    "supplier_id": purchase_order["supplier_id"],

                    "total_amount": purchase_order["total_amount"],

                    "currency": purchase_order.get(
                        "currency", "INR"
                    ),

                    "line_count": len(
                        purchase_order["lines"]
                    ),

                    "status": purchase_order["status"]

                }

            )

            print(
                "[AUDIT] PO_CREATED event recorded successfully."
            )

        else:

            print(
                "[PROCUREMENT AGENT] "
                "No validated purchase order draft available."
            )

        # --------------------------------------------------
        # STEP 6: RETURN UPDATED WORKFLOW STATE
        # --------------------------------------------------

        return {

            "procurement_products": products,

            "procurement_analysis": result,

            "purchase_order_draft": purchase_order,

            "policy_validation": validation,

            "approval_status": (

                "PENDING"

                if (
                    purchase_order
                    and validation.get("valid") is True
                )

                else "BLOCKED"

            )

        }

    except Exception as e:

        print(
            "[PROCUREMENT AGENT] Error:",
            str(e)
        )

        return {

            "procurement_analysis": {

                "status": "FAILED",

                "error": str(e)

            },

            "approval_status": "BLOCKED",

            "errors": [

                f"Procurement Agent Error: {str(e)}"

            ]

        }


# ============================================================
# 3. LLM AGGREGATOR
# ============================================================

def aggregate_results(state: SupplyChainState):

    print("\n[LLM AGGREGATOR] Generating intelligence report...")

    outputs = {

        "demand": state.get("demand_analysis"),

        "inventory": state.get("inventory_analysis"),

        "supplier": state.get("supplier_analysis"),

        "risk": state.get("risk_analysis"),

        "procurement": state.get("procurement_analysis"),

    }

    errors = state.get("errors", [])

    warnings = state.get("warnings", [])

    # --------------------------------------------------------
    # AGENT EXECUTION STATUS
    # --------------------------------------------------------

    successful_agents = []
    failed_agents = []

    for agent_name, output in outputs.items():

        if not output:

            failed_agents.append(agent_name)

        elif (
            isinstance(output, dict)
            and output.get("status") in ["FAILED", "INPUT_REQUIRED"]
        ):

            failed_agents.append(agent_name)

        else:

            successful_agents.append(agent_name)

    if failed_agents:

        if successful_agents:

            execution_status = "PARTIALLY_COMPLETED"

        else:

            execution_status = "FAILED"

    else:

        execution_status = "COMPLETED"

    # --------------------------------------------------------
    # APPROVAL AND EXECUTION INFORMATION
    # --------------------------------------------------------

    approval_information = {

        "approval_status": state.get("approval_status"),

        "approval_decision": state.get("approval_decision"),

        "purchase_order": state.get("purchase_order_draft"),

        "policy_validation": state.get("policy_validation"),

        "execution_result": state.get("execution_result"),

        "modification_count": state.get("modification_count", 0)

    }

    # --------------------------------------------------------
    # REPORT DATA
    # --------------------------------------------------------

    report_data = {

        "user_request": state.get("user_query"),

        "successful_agents": successful_agents,

        "failed_agents": failed_agents,

        "demand_analysis": outputs["demand"],

        "inventory_analysis": outputs["inventory"],

        "supplier_analysis": outputs["supplier"],

        "risk_analysis": outputs["risk"],

        "procurement_analysis": outputs["procurement"],

        "approval_information": approval_information,

        "errors": errors,

        "warnings": warnings,

        "execution_status": execution_status,

        "data_source": "Synthetic demonstration dataset"

    }

    # --------------------------------------------------------
    # LLM INSTRUCTIONS
    # --------------------------------------------------------

    system_prompt = """

    You are the Chief Supply Chain Intelligence Analyst
    of SupplyMind AI.

    Consolidate the outputs from specialized supply chain agents.

    RESPONSIBILITIES:

    1. Summarize demand trends.
    2. Identify inventory shortages.
    3. Evaluate supplier reliability.
    4. Explain cross-functional risks.
    5. Summarize procurement optimization.
    6. Explain purchase order approval decisions.
    7. Report modification and revalidation outcomes.
    8. Explain execution status.

    REPORT STRUCTURE:

    1. Executive Summary
    2. Demand Intelligence
    3. Inventory Intelligence
    4. Supplier Intelligence
    5. Risk Assessment
    6. Cross-Functional Findings
    7. Procurement Recommendations
    8. Purchase Order Approval
    9. Modification and Revalidation History
    10. Execution Status
    11. Recommended Actions

    IMPORTANT RULES:

    - Use only supplied information.
    - Never invent numerical values.
    - Never change calculated metrics.
    - Preserve optimization results.
    - Distinguish predictions from historical observations.
    - Clearly identify missing information.
    - Never claim an order was executed unless execution_result confirms it.
    - Clearly state that the dataset is synthetic.
    - Explain failed or incomplete agents.
    - Do not treat a blocked order as an approved order.

    """

    # --------------------------------------------------------
    # GENERATE REPORT
    # --------------------------------------------------------

    try:

        llm = get_llm()

        response = llm.invoke([

            SystemMessage(content=system_prompt),

            HumanMessage(
                content=json.dumps(
                    report_data,
                    indent=2,
                    default=str
                )
            )

        ])

        final_response = response.content

    except Exception as e:

        print("[LLM AGGREGATOR] Error:", str(e))

        final_response = (
            "LLM report generation failed.\n\n"
            + json.dumps(
                report_data,
                indent=2,
                default=str
            )
        )

        warnings = warnings + [
            f"Report generation fallback: {str(e)}"
        ]

    print("\n[LLM AGGREGATOR] Report generated.")

    return {

        "final_response": final_response,

        "execution_status": execution_status,

        "warnings": warnings

    }


# ============================================================
# 4. BUILD SUPPLYMIND GRAPH
# ============================================================

def build_supplymind_graph():

    builder = StateGraph(SupplyChainState)

    # ========================================================
    # REGISTER NODES
    # ========================================================

    builder.add_node(
        "supervisor",
        supervisor_agent
    )

    builder.add_node(
        "demand_agent",
        demand_agent
    )

    builder.add_node(
        "inventory_agent",
        inventory_agent
    )

    builder.add_node(
        "supplier_agent",
        supplier_agent
    )

    builder.add_node(
        "risk_agent",
        risk_node
    )

    builder.add_node(
        "procurement_agent",
        procurement_node
    )

    builder.add_node(
        "human_approval",
        human_approval_node
    )

    builder.add_node(
        "execute_purchase_order",
        execute_purchase_order_node
    )

    builder.add_node(
        "reject_purchase_order",
        rejected_purchase_order_node
    )

    builder.add_node(
        "block_purchase_order",
        blocked_purchase_order_node
    )

    builder.add_node(
        "apply_modifications",
        apply_modifications_node
    )

    builder.add_node(
        "revalidate_purchase_order",
        revalidate_purchase_order_node
    )

    builder.add_node(
        "aggregator",
        aggregate_results
    )

    # ========================================================
    # MAIN EXECUTION FLOW
    # ========================================================

    builder.add_edge(
        START,
        "supervisor"
    )

    builder.add_edge(
        "supervisor",
        "demand_agent"
    )

    builder.add_edge(
        "demand_agent",
        "inventory_agent"
    )

    builder.add_edge(
        "inventory_agent",
        "supplier_agent"
    )

    builder.add_edge(
        "supplier_agent",
        "risk_agent"
    )

    builder.add_edge(
        "risk_agent",
        "procurement_agent"
    )

    builder.add_edge(
        "procurement_agent",
        "human_approval"
    )

    # ========================================================
    # HUMAN APPROVAL ROUTING
    # ========================================================

    builder.add_conditional_edges(

        "human_approval",

        route_after_approval,

        {

            "execute": "execute_purchase_order",

            "rejected": "reject_purchase_order",

            "modify": "apply_modifications",

            "blocked": "block_purchase_order"

        }
    )

    # ========================================================
    # MODIFICATION
    # ========================================================

    builder.add_edge(
        "apply_modifications",
        "revalidate_purchase_order"
    )

    # ========================================================
    # REVALIDATION
    # ========================================================

    builder.add_conditional_edges(

        "revalidate_purchase_order",

        route_after_revalidation,

        {

            "approval": "human_approval",

            "blocked": "block_purchase_order"

        }
    )

    # ========================================================
    # EXECUTION OUTCOMES
    # ========================================================

    builder.add_edge(
        "execute_purchase_order",
        "aggregator"
    )

    builder.add_edge(
        "reject_purchase_order",
        "aggregator"
    )

    builder.add_edge(
        "block_purchase_order",
        "aggregator"
    )

    # ========================================================
    # FINAL AGGREGATION
    # ========================================================

    builder.add_edge(
        "aggregator",
        END
    )

    # ========================================================
    # CHECKPOINTING
    # ========================================================

    memory = InMemorySaver()

    graph = builder.compile(
        checkpointer=memory
    )

    print(
        "\n[SUPPLYMIND] Workflow graph compiled successfully."
    )

    print(
        "[SUPPLYMIND] Advanced approval enabled."
    )

    print(
        "[SUPPLYMIND] Modification and revalidation enabled."
    )

    return graph