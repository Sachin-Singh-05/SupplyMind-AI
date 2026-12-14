import uuid

from typing_extensions import TypedDict

from langgraph.graph import StateGraph, START, END

from langgraph.checkpoint.memory import InMemorySaver

from langgraph.types import Command

from supplymind.approvals.human_approval import (
    human_approval_node
)

from supplymind.approvals.approval_router import (
    route_after_approval
)

from supplymind.approvals.execution import (
    execute_purchase_order_node,
    rejected_purchase_order_node,
    blocked_purchase_order_node,
    modification_required_node
)


class ApprovalState(TypedDict, total=False):

    purchase_order_draft: dict

    policy_validation: dict

    approval_decision: dict

    approval_status: str

    execution_result: dict

    errors: list


def build_approval_graph():

    builder = StateGraph(ApprovalState)

    builder.add_node(
        "human_approval",
        human_approval_node
    )

    builder.add_node(
        "execute",
        execute_purchase_order_node
    )

    builder.add_node(
        "reject",
        rejected_purchase_order_node
    )

    builder.add_node(
        "block",
        blocked_purchase_order_node
    )

    builder.add_node(
        "modify",
        modification_required_node
    )

    builder.add_edge(
        START,
        "human_approval"
    )

    builder.add_conditional_edges(

        "human_approval",

        route_after_approval,

        {

            "execute": "execute",

            "rejected": "reject",

            "blocked": "block",

            "modification_required": "modify"

        }

    )

    builder.add_edge("execute", END)

    builder.add_edge("reject", END)

    builder.add_edge("block", END)

    builder.add_edge("modify", END)

    checkpointer = InMemorySaver()

    return builder.compile(
        checkpointer=checkpointer
    )


def main():

    graph = build_approval_graph()

    thread_id = str(uuid.uuid4())

    config = {

        "configurable": {

            "thread_id": thread_id

        }

    }

    initial_state = {

        "purchase_order_draft": {

            "purchase_order_id": "PO-2026-001",

            "supplier_id": "SUP-004",

            "supplier_name": "Supplier 4",

            "total_amount": 25000,

            "budget_limit": 50000,

            "supplier_risk_category": "LOW_RISK",

            "lines": [

                {

                    "product_id": "PROD-001",

                    "product_name": "Product 1",

                    "quantity": 100,

                    "unit_cost": 250,

                    "line_total": 25000

                }

            ]

        },

        "policy_validation": {

            "valid": True,

            "errors": [],

            "warnings": []

        },

        "approval_status": "PENDING"

    }

    print("\nStarting procurement approval workflow...")

    result = graph.invoke(
        initial_state,
        config=config
    )

    # Check whether the graph paused.
    if result.get("__interrupt__"):

        interrupt_data = result["__interrupt__"][0].value

        print("\n" + "=" * 60)

        print("HUMAN APPROVAL REQUIRED")

        print("=" * 60)

        print("\nPurchase Order:")

        print(
            interrupt_data["purchase_order"]
        )

        print("\nInstructions:")

        for instruction in interrupt_data["instructions"]:

            print("-", instruction)

        print("\n1. APPROVE")

        print("2. REJECT")

        choice = input(
            "\nEnter your decision: "
        ).strip().upper()

        if choice == "1" or choice == "APPROVE":

            decision = {

                "decision": "APPROVE",

                "reviewer": "ADMIN",

                "comments": "Purchase order approved."

            }

        elif choice == "2" or choice == "REJECT":

            decision = {

                "decision": "REJECT",

                "reviewer": "ADMIN",

                "comments": "Purchase order rejected."

            }

        else:

            print("Invalid decision.")

            return

        print("\nResuming workflow...")

        result = graph.invoke(

            Command(resume=decision),

            config=config

        )

    print("\n" + "=" * 60)

    print("PROCUREMENT WORKFLOW RESULT")

    print("=" * 60)

    print(
        "Approval Status:",
        result.get("approval_status")
    )

    print(
        "Approval Decision:",
        result.get("approval_decision")
    )

    print(
        "Execution Result:",
        result.get("execution_result")
    )


if __name__ == "__main__":

    main()