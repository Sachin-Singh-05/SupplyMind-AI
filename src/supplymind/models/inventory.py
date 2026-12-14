import pandas as pd
import numpy as np

from pathlib import Path
from statistics import NormalDist


BASE_DIR = Path(__file__).resolve().parents[3]

DATA_DIR = BASE_DIR / "data" / "raw"

OUTPUT_DIR = BASE_DIR / "data" / "processed"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ------------------------------------------
# 1. Load datasets
# ------------------------------------------

def load_data():

    products = pd.read_csv(
        DATA_DIR / "products.csv"
    )

    sales = pd.read_csv(
        DATA_DIR / "sales.csv"
    )

    inventory = pd.read_csv(
        DATA_DIR / "inventory.csv"
    )

    suppliers = pd.read_csv(
        DATA_DIR / "suppliers.csv"
    )

    sales["date"] = pd.to_datetime(
        sales["date"]
    )

    return products, sales, inventory, suppliers


# ------------------------------------------
# 2. Calculate demand statistics
# ------------------------------------------

def calculate_demand_statistics(sales):

    demand_stats = (

        sales.groupby("product_id")

        .agg(

            average_daily_demand=(
                "quantity_sold", "mean"
            ),

            demand_std=(
                "quantity_sold", "std"
            ),

            total_demand=(
                "quantity_sold", "sum"
            )

        )

        .reset_index()

    )

    demand_stats["demand_std"] = (
        demand_stats["demand_std"].fillna(0)
    )

    demand_stats["annual_demand"] = (
        demand_stats["average_daily_demand"] * 365
    )

    return demand_stats


# ------------------------------------------
# 3. Calculate safety stock
# ------------------------------------------

def calculate_safety_stock(
    average_demand,
    demand_std,
    average_lead_time,
    lead_time_std,
    service_level=0.95
):

    z_score = NormalDist().inv_cdf(service_level)

    variance = (

        average_lead_time * demand_std**2

        +

        average_demand**2 * lead_time_std**2

    )

    safety_stock = z_score * np.sqrt(variance)

    return int(np.ceil(safety_stock))


# ------------------------------------------
# 4. Calculate reorder point
# ------------------------------------------

def calculate_reorder_point(
    average_demand,
    average_lead_time,
    safety_stock
):

    reorder_point = (

        average_demand * average_lead_time

        +

        safety_stock

    )

    return int(np.ceil(reorder_point))


# ------------------------------------------
# 5. Calculate EOQ
# ------------------------------------------

def calculate_eoq(
    annual_demand,
    ordering_cost=500,
    unit_cost=100,
    holding_cost_rate=0.25
):

    holding_cost = unit_cost * holding_cost_rate

    if holding_cost <= 0:

        raise ValueError(
            "Holding cost must be positive"
        )

    if annual_demand <= 0:

        return 0

    eoq = np.sqrt(

        (2 * annual_demand * ordering_cost)

        /

        holding_cost

    )

    return int(np.ceil(eoq))


# ------------------------------------------
# 6. Inventory analysis
# ------------------------------------------

def analyze_inventory(service_level=0.95):

    products, sales, inventory, suppliers = load_data()

    demand_stats = calculate_demand_statistics(
        sales
    )

    # Merge datasets

    df = (

        products

        .merge(
            inventory,
            on="product_id"
        )

        .merge(
            suppliers,
            on="supplier_id"
        )

        .merge(
            demand_stats,
            on="product_id"
        )

    )

    # Inventory position

    df["inventory_position"] = (

        df["stock_quantity"]

        -

        df["reserved_quantity"]

    )

    # Calculate safety stock

    df["safety_stock"] = df.apply(

        lambda row: calculate_safety_stock(

            row["average_daily_demand"],

            row["demand_std"],

            row["average_lead_time"],

            # Initial approximation.
            # We'll calculate actual supplier
            # lead-time variability from delivery
            # history in Phase 4.

            row["average_lead_time"] * 0.20,

            service_level

        ),

        axis=1

    )

    # Reorder point

    df["reorder_point"] = df.apply(

        lambda row: calculate_reorder_point(

            row["average_daily_demand"],

            row["average_lead_time"],

            row["safety_stock"]

        ),

        axis=1

    )

    # EOQ

    df["eoq"] = df.apply(

        lambda row: calculate_eoq(

            row["annual_demand"],

            ordering_cost=500,

            unit_cost=row["unit_cost"]

        ),

        axis=1

    )

    # Days of inventory remaining

    df["days_of_inventory"] = (

        df["inventory_position"]

        /

        df["average_daily_demand"].replace(0, np.nan)

    )

    # Replenishment decision

    df["replenishment_required"] = (

        df["inventory_position"]

        <=

        df["reorder_point"]

    )

    # Recommended order quantity

    df["recommended_order_quantity"] = np.where(

        df["replenishment_required"],

        df["eoq"],

        0

    )

    # Estimated procurement cost

    df["estimated_order_cost"] = (

        df["recommended_order_quantity"]

        *

        df["unit_cost"]

        *

        df["unit_price_factor"]

    )

    # Risk categorization

    df["inventory_status"] = np.select(

        [

            df["inventory_position"] <= df["safety_stock"],

            df["inventory_position"] <= df["reorder_point"]

        ],

        [

            "CRITICAL",

            "REORDER_REQUIRED"

        ],

        default="HEALTHY"

    )

    # Save results

    output_file = (

        OUTPUT_DIR / "inventory_analysis.csv"

    )

    df.to_csv(
        output_file,
        index=False
    )

    print("\nINVENTORY ANALYSIS COMPLETED")

    print("\nInventory Status:")

    print(
        df["inventory_status"].value_counts()
    )

    print("\nProducts Requiring Replenishment:")

    print(
        df[df["replenishment_required"]][
            [
                "product_id",
                "inventory_position",
                "reorder_point",
                "eoq",
                "recommended_order_quantity"
            ]
        ]
    )

    print("\nResults saved:", output_file)

    return df


if __name__ == "__main__":

    analyze_inventory()