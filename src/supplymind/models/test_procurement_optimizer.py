from supplymind.data.procurement_data import (
    build_procurement_products
)

from supplymind.models.procurement_optimizer import (
    optimize_procurement
)


def main():

    # --------------------------------------------------------
    # LOAD PROCUREMENT DATA
    # --------------------------------------------------------

    products = build_procurement_products()

    print("\nTOTAL PRODUCTS:", len(products))

    # --------------------------------------------------------
    # RUN OPTIMIZER
    # --------------------------------------------------------

    result = optimize_procurement(
        products=products,
        budget=50000
    )

    # --------------------------------------------------------
    # DISPLAY RESULT
    # --------------------------------------------------------

    print("\n" + "=" * 60)

    print("SUPPLYMIND PROCUREMENT OPTIMIZATION REPORT")

    print("=" * 60)

    print("\nOPTIMIZATION STATUS:")
    print(result["status"])

    print("\nFINANCIAL SUMMARY:")

    print(
        "Budget:",
        result["budget"]
    )

    print(
        "Estimated Cost:",
        result["total_estimated_cost"]
    )

    print(
        "Remaining Budget:",
        result["remaining_budget"]
    )

    print("\nPRODUCT COVERAGE:")

    print(
        "Products Covered:",
        result["fulfilled_products"],
        "/",
        result["total_products"]
    )

    print(
        "Coverage Percentage:",
        result["product_coverage_percentage"]
    )

    print(
        "Quantity Fulfillment:",
        result["quantity_fulfillment_percentage"]
    )

    print("\nPROCUREMENT RECOMMENDATIONS:")

    for item in result["recommendations"]:

        print("\n", item)

    print("\nUNFULFILLED REQUIREMENTS:")

    for item in result["unfulfilled_products"]:

        print("\n", item)


if __name__ == "__main__":

    main()
