import pandas as pd

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[3]

DATA_DIR = BASE_DIR / "data" / "raw"

OUTPUT_DIR = BASE_DIR / "data" / "processed"


def calculate_supplier_scores():

    suppliers = pd.read_csv(

        DATA_DIR / "suppliers.csv"

    )

    # Reliability

    suppliers["reliability_component"] = (

        suppliers["reliability_score"]

    )

    # Delivery performance

    max_lead_time = suppliers[
        "average_lead_time"
    ].max()

    suppliers["delivery_component"] = (

        1 -

        suppliers["average_lead_time"]

        /

        max_lead_time

    )

    # Quality performance

    suppliers["quality_component"] = (

        1 -

        suppliers["defect_rate"]

    )

    # Cost competitiveness

    suppliers["cost_component"] = (

        1 -

        (

            suppliers["unit_price_factor"] - 0.90

        )

        /

        (1.15 - 0.90)

    )

    # Supplier score

    suppliers["supplier_score"] = (

        0.35 * suppliers["reliability_component"]

        +

        0.25 * suppliers["delivery_component"]

        +

        0.20 * suppliers["quality_component"]

        +

        0.20 * suppliers["cost_component"]

    )

    suppliers["supplier_score"] = (

        suppliers["supplier_score"] * 100

    )

    # Supplier categorization

    suppliers["supplier_category"] = pd.cut(

        suppliers["supplier_score"],

        bins=[-1, 50, 70, 85, 101],

        labels=[

            "HIGH_RISK",

            "MODERATE_RISK",

            "LOW_RISK",

            "EXCELLENT"

        ]

    )

    suppliers = suppliers.sort_values(

        "supplier_score",

        ascending=False

    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    suppliers.to_csv(

        OUTPUT_DIR / "supplier_analysis.csv",

        index=False

    )

    print("\nSUPPLIER INTELLIGENCE RESULTS")

    print(

        suppliers[

            [

                "supplier_id",

                "supplier_score",

                "supplier_category"

            ]

        ]

    )

    return suppliers


if __name__ == "__main__":

    calculate_supplier_scores()