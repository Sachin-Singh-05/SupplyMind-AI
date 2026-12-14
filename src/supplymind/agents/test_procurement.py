from supplymind.data.procurement_data import (
    build_procurement_products
)

from supplymind.agents.procurement_agent import (
    run_procurement_agent
)


def main():

    products = build_procurement_products()

    result = run_procurement_agent(

        inventory_analysis={},

        supplier_analysis={},

        risk_analysis={},

        products=products,

        budget=50000

    )

    print("\nPROCUREMENT STATUS:")
    print(result["status"])

    print("\nOPTIMIZATION RESULT:")
    print(result["optimization_result"])

    print("\nPURCHASE ORDER:")
    print(result["purchase_order_draft"])

    print("\nPOLICY VALIDATION:")
    print(result["policy_validation"])

    print("\nDEFERRED RECOMMENDATIONS:")
    print(result.get("deferred_recommendations", []))


if __name__ == "__main__":

    main()