import pandas as pd

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[3]

DATA_DIR = BASE_DIR / "data" / "raw"

PROCESSED_DIR = BASE_DIR / "data" / "processed"


def generate_procurement_recommendations():

    inventory = pd.read_csv(

        PROCESSED_DIR / "inventory_analysis.csv"

    )

    suppliers = pd.read_csv(

        PROCESSED_DIR / "supplier_analysis.csv"

    )

    products = pd.read_csv(

        DATA_DIR / "products.csv"

    )

    # Select products requiring replenishment

    required_products = inventory[

        inventory["replenishment_required"] == True

    ].copy()

    # Merge supplier intelligence

    required_products = required_products.merge(

        suppliers[

            [

                "supplier_id",

                "supplier_score",

                "supplier_category"

            ]

        ],

        on="supplier_id",

        how="left"

    )

    # Procurement priority

    required_products["priority"] = "NORMAL"

    required_products.loc[

        required_products["inventory_status"] == "CRITICAL",

        "priority"

    ] = "HIGH"

    # Supplier approval eligibility

    required_products["supplier_eligible"] = (

        required_products["supplier_category"].isin(

            ["EXCELLENT", "LOW_RISK"]

        )

    )

    # Generate recommendations

    required_products["recommendation"] = (

        required_products["supplier_eligible"].map(

            {

                True: "READY_FOR_REVIEW",

                False: "SUPPLIER_REVIEW_REQUIRED"

            }

        )

    )

    # Sort critical products first

    required_products = required_products.sort_values(

        ["priority", "supplier_score"],

        ascending=[True, False]

    )

    required_products.to_csv(

        PROCESSED_DIR / "procurement_recommendations.csv",

        index=False

    )

    print("\nPROCUREMENT RECOMMENDATIONS")

    print(

        required_products[

            [

                "product_id",

                "supplier_id",

                "supplier_score",

                "priority",

                "recommended_order_quantity",

                "estimated_order_cost",

                "recommendation"

            ]

        ]

    )

    return required_products


if __name__ == "__main__":

    generate_procurement_recommendations()