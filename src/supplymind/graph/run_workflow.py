import uuid
import json

from langgraph.types import Command

from supplymind.graph.workflow import build_supplymind_graph


# ============================================================
# 1. HUMAN DECISION COLLECTION
# ============================================================

def collect_human_decision():

    while True:

        print("\n" + "=" * 65)
        print("HUMAN PROCUREMENT APPROVAL")
        print("=" * 65)

        print("\nAvailable decisions:")

        print("1. APPROVE")
        print("2. REJECT")
        print("3. MODIFY")

        choice = input(
            "\nSelect your decision (1/2/3): "
        ).strip()

        # ----------------------------------------------------
        # APPROVE
        # ----------------------------------------------------

        if choice == "1":

            comments = input(
                "\nApproval comments: "
            ).strip()

            return {

                "decision": "APPROVE",

                "reviewer": "Procurement Manager",

                "comments": comments

            }

        # ----------------------------------------------------
        # REJECT
        # ----------------------------------------------------

        elif choice == "2":

            comments = input(
                "\nReason for rejection: "
            ).strip()

            return {

                "decision": "REJECT",

                "reviewer": "Procurement Manager",

                "comments": comments

            }

        # ----------------------------------------------------
        # MODIFY
        # ----------------------------------------------------

        elif choice == "3":

            print("\nEnter product quantity modifications.")

            print(
                "Enter DONE when you have finished."
            )

            modifications = {}

            while True:

                product_id = input(
                    "\nEnter product ID (or DONE): "
                ).strip()

                if product_id.upper() == "DONE":
                    break

                if not product_id:
                    print("Product ID cannot be empty.")
                    continue

                if product_id in modifications:
                    print("This product already has a modification.")
                    continue

                try:

                    quantity = int(
                        input("Enter new quantity: ")
                    )

                    if quantity <= 0:

                        print(
                            "Quantity must be greater than zero."
                        )

                        continue

                    modifications[product_id] = quantity

                except ValueError:

                    print(
                        "Please enter a valid integer quantity."
                    )

            if not modifications:

                print(
                    "\nNo modifications entered. "
                    "Please try again."
                )

                continue

            comments = input(
                "\nReason for modification: "
            ).strip()

            return {

                "decision": "MODIFY",

                "reviewer": "Procurement Manager",

                "comments": comments,

                "modified_quantities": modifications

            }

        else:

            print(
                "\nInvalid choice. Select 1, 2, or 3."
            )


# ============================================================
# 2. DISPLAY APPROVAL REQUEST
# ============================================================

def display_approval_request(interrupt_data):

    print("\n" + "=" * 65)

    print("PURCHASE ORDER REQUIRES HUMAN APPROVAL")

    print("=" * 65)

    print(
        json.dumps(
            interrupt_data,
            indent=4,
            default=str
        )
    )


# ============================================================
# 3. HANDLE LANGGRAPH INTERRUPTS
# ============================================================

def handle_workflow_interrupts(graph, result, config):

    while result.get("__interrupt__"):

        interrupts = result["__interrupt__"]

        # Get the first interruption
        interrupt_data = interrupts[0].value

        # Display purchase order and policy validation
        display_approval_request(
            interrupt_data
        )

        # Collect human decision
        human_response = collect_human_decision()

        print("\n[SUPPLYMIND] Resuming workflow...")

        print(
            "[SUPPLYMIND] Human decision:",
            human_response["decision"]
        )

        # Resume the SAME graph thread
        result = graph.invoke(

            Command(
                resume=human_response
            ),

            config=config

        )

        print(
            "\n[SUPPLYMIND] Workflow resumed successfully."
        )

    return result


# ============================================================
# 4. DISPLAY AGENT RESULTS
# ============================================================

def display_agent_results(result):

    agent_results = {

        "Demand Agent": result.get(
            "demand_analysis", {}
        ),

        "Inventory Agent": result.get(
            "inventory_analysis", {}
        ),

        "Supplier Agent": result.get(
            "supplier_analysis", {}
        ),

        "Risk Intelligence Agent": result.get(
            "risk_analysis", {}
        ),

        "Procurement Intelligence Agent": result.get(
            "procurement_analysis", {}
        )

    }

    for agent_name, agent_result in agent_results.items():

        print("\n" + "-" * 65)

        print(agent_name.upper())

        print("-" * 65)

        print(
            json.dumps(
                agent_result,
                indent=4,
                default=str
            )
        )


# ============================================================
# 5. DISPLAY PROCUREMENT APPROVAL RESULTS
# ============================================================

def display_approval_results(result):

    print("\n" + "=" * 65)

    print("PROCUREMENT APPROVAL RESULTS")

    print("=" * 65)

    print(
        "\nApproval Status:",
        result.get("approval_status", "NOT_AVAILABLE")
    )

    print(
        "\nApproval Decision:"
    )

    print(
        json.dumps(
            result.get("approval_decision"),
            indent=4,
            default=str
        )
    )

    print(
        "\nPurchase Order:"
    )

    print(
        json.dumps(
            result.get("purchase_order_draft"),
            indent=4,
            default=str
        )
    )

    print(
        "\nPolicy Validation:"
    )

    print(
        json.dumps(
            result.get("policy_validation"),
            indent=4,
            default=str
        )
    )

    print(
        "\nExecution Result:"
    )

    print(
        json.dumps(
            result.get("execution_result"),
            indent=4,
            default=str
        )
    )

    print(
        "\nModification Rounds:",
        result.get("modification_count", 0)
    )


# ============================================================
# 6. MAIN APPLICATION
# ============================================================

def main():

    # ========================================================
    # BUILD LANGGRAPH
    # ========================================================

    graph = build_supplymind_graph()

    # ========================================================
    # USER REQUEST
    # ========================================================

    user_query = input(
        "\nEnter your supply chain request: "
    )

    # ========================================================
    # INITIAL GRAPH STATE
    # ========================================================

    initial_state = {

        # User request
        "user_query": user_query,

        # Supervisor
        "selected_agents": [],

        "supervisor_reasoning": "",

        # Analytical agents
        "demand_analysis": {},

        "inventory_analysis": {},

        "supplier_analysis": {},

        # Advanced agents
        "risk_analysis": {},

        "procurement_analysis": {},

        # Procurement configuration
        "procurement_products": [],

        "procurement_budget": 50000,

        # Purchase order
        "purchase_order_draft": {},

        "policy_validation": {},

        # Human approval
        "approval_decision": {},

        "approval_status": "PENDING",

        # Modification
        "modification_count": 0,

        # Execution
        "execution_result": {},

        # Final report
        "final_response": "",

        "execution_status": "STARTED",

        # Errors and warnings
        "errors": [],

        "warnings": []

    }

    # ========================================================
    # GRAPH CONFIGURATION
    # ========================================================

    thread_id = str(uuid.uuid4())

    config = {

        "configurable": {

            "thread_id": thread_id

        },

        "recursion_limit": 50

    }

    # ========================================================
    # START WORKFLOW
    # ========================================================

    print("\n" + "=" * 65)

    print(
        "SUPPLYMIND AI - AUTONOMOUS SUPPLY CHAIN INTELLIGENCE"
    )

    print("=" * 65)

    print(
        "\n[SUPPLYMIND] Workflow execution started."
    )

    print(
        "\n[SUPPLYMIND] Thread ID:",
        thread_id
    )

    # ========================================================
    # INITIAL GRAPH INVOCATION
    # ========================================================

    try:

        result = graph.invoke(

            initial_state,

            config=config

        )

        # ====================================================
        # HANDLE HUMAN APPROVAL INTERRUPTS
        # ====================================================

        result = handle_workflow_interrupts(

            graph=graph,

            result=result,

            config=config

        )

    except Exception as e:

        print(
            "\n[SUPPLYMIND] Workflow execution failed:",
            str(e)
        )

        raise

    # ========================================================
    # DISPLAY SUPERVISOR RESULTS
    # ========================================================

    print("\n" + "=" * 65)

    print("SUPERVISOR INTELLIGENCE")

    print("=" * 65)

    print(
        "\nSupervisor Reasoning:\n",
        result.get("supervisor_reasoning", "")
    )

    print(
        "\nSelected Agents:",
        result.get("selected_agents", [])
    )

    # ========================================================
    # DISPLAY INDIVIDUAL AGENT RESULTS
    # ========================================================

    display_agent_results(result)

    # ========================================================
    # DISPLAY APPROVAL RESULTS
    # ========================================================

    display_approval_results(result)

    # ========================================================
    # FINAL AGGREGATED REPORT
    # ========================================================

    print("\n" + "=" * 65)

    print("FINAL SUPPLY CHAIN INTELLIGENCE REPORT")

    print("=" * 65)

    print(
        result.get(
            "final_response",
            "No final report generated."
        )
    )

    # ========================================================
    # EXECUTION STATUS
    # ========================================================

    print("\n" + "=" * 65)

    print(
        "WORKFLOW EXECUTION STATUS:",
        result.get("execution_status")
    )

    print(
        "APPROVAL STATUS:",
        result.get("approval_status")
    )

    print("=" * 65)

    # ========================================================
    # ERRORS
    # ========================================================

    if result.get("errors"):

        print("\nWORKFLOW ERRORS")

        for error in result["errors"]:

            print("-", error)

    # ========================================================
    # WARNINGS
    # ========================================================

    if result.get("warnings"):

        print("\nWORKFLOW WARNINGS")

        for warning in result["warnings"]:

            print("-", warning)

    print(
        "\n[SUPPLYMIND] Workflow execution finished."
    )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    main()