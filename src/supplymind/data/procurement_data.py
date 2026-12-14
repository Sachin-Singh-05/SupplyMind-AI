from pathlib import Path

import pandas as pd


# ============================================================
# PROJECT PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[3]

INVENTORY_FILE = (
    BASE_DIR / "data" / "processed" / "inventory_analysis.csv"
)

PRODUCT_FILE = (
    BASE_DIR / "data" / "raw" / "products.csv"
)


# ============================================================
# COLUMN RESOLUTION
# ============================================================

def find_column(dataframe, possible_names):

    for name in possible_names:

        if name in dataframe.columns:
            return name

    return None


# ============================================================
# BUILD PROCUREMENT PRODUCT RECORDS
# ============================================================

def build_procurement_products():

    print("\n[PROCUREMENT DATA] Loading product records...")

    # --------------------------------------------------------
    # CHECK FILES
    # --------------------------------------------------------

    if not INVENTORY_FILE.exists():

        raise FileNotFoundError(
            f"Inventory analysis not found: {INVENTORY_FILE}"
        )

    if not PRODUCT_FILE.exists():

        raise FileNotFoundError(
            f"Product master data not found: {PRODUCT_FILE}"
        )

    # --------------------------------------------------------
    # LOAD DATASETS
    # --------------------------------------------------------

    inventory_df = pd.read_csv(INVENTORY_FILE)

    products_df = pd.read_csv(PRODUCT_FILE)

    if inventory_df.empty:

        print("[PROCUREMENT DATA] Inventory analysis is empty.")

        return []

    if products_df.empty:

        raise ValueError("Product master data is empty.")

    # --------------------------------------------------------
    # IDENTIFY PRODUCT ID COLUMNS
    # --------------------------------------------------------

    inventory_id = find_column(
        inventory_df,
        ["product_id", "product"]
    )

    products_id = find_column(
        products_df,
        ["product_id", "product"]
    )

    if not inventory_id or not products_id:

        raise ValueError(
            "Product ID column missing from inventory "
            "or product data."
        )

    # --------------------------------------------------------
    # IDENTIFY IMPORTANT INVENTORY COLUMNS
    # --------------------------------------------------------

    quantity_column = find_column(
        inventory_df,
        [
            "recommended_order_quantity",
            "recommended_quantity",
            "order_quantity"
        ]
    )

    inventory_status_column = find_column(
        inventory_df,
        ["status", "inventory_status"]
    )

    inventory_cost_column = find_column(
        inventory_df,
        ["unit_cost", "cost_per_unit"]
    )

    inventory_supplier_column = find_column(
        inventory_df,
        ["supplier_id"]
    )

    if not quantity_column:

        raise ValueError(
            "Recommended order quantity column not found "
            "in inventory_analysis.csv"
        )

    if not inventory_status_column:

        raise ValueError(
            "Inventory status column not found. "
            "Expected 'status' or 'inventory_status'."
        )

    # --------------------------------------------------------
    # IDENTIFY PRODUCT MASTER COLUMNS
    # --------------------------------------------------------

    product_name_column = find_column(
        products_df,
        ["product_name", "name"]
    )

    product_cost_column = find_column(
        products_df,
        ["unit_cost", "cost", "price"]
    )

    product_supplier_column = find_column(
        products_df,
        ["supplier_id"]
    )

    # --------------------------------------------------------
    # MERGE INVENTORY WITH PRODUCT MASTER
    # --------------------------------------------------------

    merged_df = inventory_df.merge(
        products_df,
        left_on=inventory_id,
        right_on=products_id,
        how="left",
        suffixes=("_inventory", "_product")
    )

    # --------------------------------------------------------
    # VALIDATE PRODUCT MATCHES
    # --------------------------------------------------------

    unmatched_products = merged_df[
        merged_df[products_id].isna()
    ]

    if not unmatched_products.empty:

        missing_ids = (
            unmatched_products[inventory_id]
            .astype(str)
            .tolist()
        )

        raise ValueError(
            f"Product master records missing for: {missing_ids}"
        )

    # --------------------------------------------------------
    # CONVERT RECOMMENDED QUANTITY TO NUMERIC
    # --------------------------------------------------------

    merged_df[quantity_column] = pd.to_numeric(
        merged_df[quantity_column],
        errors="coerce"
    ).fillna(0)

    # --------------------------------------------------------
    # FILTER PRODUCTS REQUIRING REPLENISHMENT
    # --------------------------------------------------------

    merged_df[inventory_status_column] = (
        merged_df[inventory_status_column]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    procurement_df = merged_df[
        (
            merged_df[quantity_column] > 0
        )
        &
        (
            merged_df[inventory_status_column].isin(
                ["CRITICAL", "REORDER_REQUIRED"]
            )
        )
    ].copy()

    # ========================================================
    # HELPER: GET FIRST VALID VALUE
    # ========================================================

    def get_first_valid_value(row, possible_columns):

        for column in possible_columns:

            if column not in row.index:
                continue

            value = row[column]

            if pd.notna(value):

                return value

        return None

    # ========================================================
    # BUILD OPTIMIZER INPUT
    # ========================================================

    procurement_products = []

    for _, row in procurement_df.iterrows():

        # ----------------------------------------------------
        # PRODUCT ID
        # ----------------------------------------------------

        product_id = row[inventory_id]

        # ----------------------------------------------------
        # UNIT COST
        # ----------------------------------------------------

        unit_cost = get_first_valid_value(
            row,
            [
                "unit_cost_inventory",
                "unit_cost_product",
                "unit_cost",
                "cost_per_unit_inventory",
                "cost_per_unit_product",
                "cost_per_unit",
                "price_inventory",
                "price_product",
                "price",
                "cost"
            ]
        )

        if unit_cost is None:

            raise ValueError(
                f"Unit cost missing for product {product_id}. "
                f"Available columns: {row.index.tolist()}"
            )

        unit_cost = float(unit_cost)

        if unit_cost <= 0:

            raise ValueError(
                f"Invalid unit cost for product "
                f"{product_id}: {unit_cost}"
            )

        # ----------------------------------------------------
        # SUPPLIER ID
        # ----------------------------------------------------

        supplier_id = get_first_valid_value(
            row,
            [
                "supplier_id_inventory",
                "supplier_id_product",
                "supplier_id"
            ]
        )

        if supplier_id is None:

            raise ValueError(
                f"Supplier ID missing for product {product_id}"
            )

        # ----------------------------------------------------
        # PRODUCT NAME
        # ----------------------------------------------------

        product_name = get_first_valid_value(
            row,
            [
                "product_name_product",
                "product_name_inventory",
                "product_name",
                "name"
            ]
        )

        if product_name is None:

            product_name = str(product_id)

        # ----------------------------------------------------
        # RECOMMENDED QUANTITY
        # ----------------------------------------------------

        recommended_quantity = pd.to_numeric(
            row[quantity_column],
            errors="coerce"
        )

        if pd.isna(recommended_quantity):
            continue

        recommended_quantity = int(recommended_quantity)

        if recommended_quantity <= 0:
            continue

        # ----------------------------------------------------
        # INVENTORY STATUS
        # ----------------------------------------------------

        inventory_status = str(
            row[inventory_status_column]
        ).strip().upper()

        if inventory_status not in [
            "CRITICAL",
            "REORDER_REQUIRED"
        ]:

            continue

        # ----------------------------------------------------
        # CREATE PROCUREMENT RECORD
        # ----------------------------------------------------

        procurement_products.append({

            "product_id": str(product_id),

            "product_name": str(product_name),

            "supplier_id": str(supplier_id),

            "unit_cost": unit_cost,

            "recommended_quantity": recommended_quantity,

            "inventory_status": inventory_status

        })

    # ========================================================
    # SUMMARY
    # ========================================================

    print(
        f"\n[PROCUREMENT DATA] "
        f"{len(procurement_products)} products extracted."
    )

    critical_count = sum(
        1
        for product in procurement_products
        if product["inventory_status"] == "CRITICAL"
    )

    reorder_count = sum(
        1
        for product in procurement_products
        if product["inventory_status"] == "REORDER_REQUIRED"
    )

    print(f"[PROCUREMENT DATA] Critical products: {critical_count}")

    print(f"[PROCUREMENT DATA] Reorder-required products: {reorder_count}")

    return procurement_products


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":

    records = build_procurement_products()

    print("\nPROCUREMENT PRODUCTS")

    for product in records[:10]:

        print(product)

    print("\nTOTAL PRODUCTS:", len(records))