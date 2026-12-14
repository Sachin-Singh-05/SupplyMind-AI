import numpy as np
import pandas as pd
from pathlib import Path

np.random.seed(42)

BASE_DIR = Path(__file__).resolve().parents[3]
DATA_DIR = BASE_DIR / "data" / "raw"

DATA_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------
# 1. Generate Products
# ---------------------------------

products = []

for i in range(1, 101):

    products.append({

        "product_id": f"P{i:03}",

        "product_name": f"Product_{i}",

        "category": np.random.choice(
            ["Electronics", "Clothing", "Furniture", "Food"]
        ),

        "unit_cost": np.random.randint(100, 5000),

        "selling_price": np.random.randint(200, 7000),

        "supplier_id": f"S{np.random.randint(1, 16):03}"

    })


products_df = pd.DataFrame(products)


# ---------------------------------
# 2. Generate Suppliers
# ---------------------------------

suppliers = []

for i in range(1, 16):

    suppliers.append({

        "supplier_id": f"S{i:03}",

        "supplier_name": f"Supplier_{i}",

        "reliability_score": round(
            np.random.uniform(0.65, 0.99), 2
        ),

        "average_lead_time": np.random.randint(3, 20),

        "defect_rate": round(
            np.random.uniform(0.01, 0.15), 3
        ),

        "unit_price_factor": round(
            np.random.uniform(0.90, 1.15), 2
        )

    })


suppliers_df = pd.DataFrame(suppliers)


# ---------------------------------
# 3. Generate Warehouses
# ---------------------------------

warehouses = []

for i in range(1, 6):

    warehouses.append({

        "warehouse_id": f"W{i:03}",

        "warehouse_name": f"Warehouse_{i}",

        "capacity": np.random.randint(5000, 15000)

    })


warehouses_df = pd.DataFrame(warehouses)


# ---------------------------------
# 4. Generate Sales History
# ---------------------------------

dates = pd.date_range(
    end=pd.Timestamp.today().normalize(),
    periods=365,
    freq="D"
)

sales = []

for product in products:

    base_demand = np.random.randint(10, 100)

    for date in dates:

        weekly_seasonality = (
            1 + 0.20 * np.sin(2 * np.pi * date.dayofweek / 7)
        )

        yearly_seasonality = (
            1 + 0.15 * np.sin(2 * np.pi * date.dayofyear / 365)
        )

        demand = (
            base_demand
            * weekly_seasonality
            * yearly_seasonality
            + np.random.normal(0, 5)
        )

        quantity = max(0, int(demand))

        sales.append({

            "date": date,

            "product_id": product["product_id"],

            "quantity_sold": quantity

        })


sales_df = pd.DataFrame(sales)


# ---------------------------------
# 5. Generate Inventory
# ---------------------------------

inventory = []

for product in products:

    inventory.append({

        "product_id": product["product_id"],

        "warehouse_id": np.random.choice(
            warehouses_df["warehouse_id"]
        ),

        "stock_quantity": np.random.randint(20, 1000),

        "reserved_quantity": np.random.randint(0, 20)

    })


inventory_df = pd.DataFrame(inventory)


# ---------------------------------
# 6. Save datasets
# ---------------------------------

datasets = {

    "products.csv": products_df,

    "suppliers.csv": suppliers_df,

    "warehouses.csv": warehouses_df,

    "sales.csv": sales_df,

    "inventory.csv": inventory_df

}


for filename, dataframe in datasets.items():

    dataframe.to_csv(DATA_DIR / filename, index=False)

    print(f"Generated: {filename}")


print("\nAll datasets generated successfully!")

print("Products:", len(products_df))

print("Suppliers:", len(suppliers_df))

print("Sales records:", len(sales_df))

print("Inventory records:", len(inventory_df))