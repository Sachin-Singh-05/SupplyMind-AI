from supplymind.tools.supply_chain_tools import (

    get_demand_trends,

    get_top_demand_products,

    get_inventory_summary,

    get_critical_products,

    get_supplier_summary,

    get_lowest_scoring_suppliers

)


def main():

    print("\n========== DEMAND TOOL ==========")

    print(
        get_demand_trends.invoke({
            "period_days": 30
        })
    )

    print(
        get_top_demand_products.invoke({
            "limit": 5
        })
    )

    print("\n========== INVENTORY TOOL ==========")

    print(
        get_inventory_summary.invoke({})
    )

    print(
        get_critical_products.invoke({
            "limit": 5
        })
    )

    print("\n========== SUPPLIER TOOL ==========")

    print(
        get_supplier_summary.invoke({})
    )

    print(
        get_lowest_scoring_suppliers.invoke({
            "limit": 5
        })
    )


if __name__ == "__main__":

    main()