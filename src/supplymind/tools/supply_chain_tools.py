from pathlib import Path
import json

import pandas as pd

from langchain_core.tools import tool


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[3]

DATA_DIR = BASE_DIR / "data"

RAW_DIR = DATA_DIR / "raw"

PROCESSED_DIR = DATA_DIR / "processed"


SALES_FILE = RAW_DIR / "sales.csv"

INVENTORY_FILE = PROCESSED_DIR / "inventory_analysis.csv"

SUPPLIER_FILE = PROCESSED_DIR / "supplier_analysis.csv"


# --------------------------------------------------
# HELPER FUNCTION
# --------------------------------------------------

def dataframe_to_json(data):

    return json.dumps(
        data,
        indent=2,
        default=str
    )


# ==================================================
# DEMAND INTELLIGENCE TOOLS
# ==================================================

@tool
def get_demand_trends(period_days: int = 30) -> str:
    """
    Analyze historical sales demand.

    Compares demand during the latest period with
    the preceding period.

    Args:
        period_days: Number of days in each period.
    """

    if not 1 <= period_days <= 90:
        return "period_days must be between 1 and 90."

    df = pd.read_csv(SALES_FILE)

    df["date"] = pd.to_datetime(df["date"])

    latest_date = df["date"].max()

    recent = df[
        df["date"] > latest_date - pd.Timedelta(days=period_days)
    ]

    previous = df[
        (df["date"] <= latest_date - pd.Timedelta(days=period_days))
        &
        (df["date"] > latest_date - pd.Timedelta(days=2 * period_days))
    ]

    recent_demand = float(recent["quantity_sold"].sum())

    previous_demand = float(previous["quantity_sold"].sum())

    if previous_demand > 0:

        growth = (
            (recent_demand - previous_demand)
            / previous_demand
        ) * 100

    else:

        growth = None

    result = {

        "period_days": period_days,

        "recent_demand": recent_demand,

        "previous_demand": previous_demand,

        "growth_percentage": (
            round(growth, 2)
            if growth is not None
            else None
        ),

        "trend": (
            "INCREASING"
            if growth is not None and growth > 0
            else "DECREASING"
            if growth is not None and growth < 0
            else "STABLE_OR_INSUFFICIENT_DATA"
        )

    }

    return dataframe_to_json(result)


@tool
def get_top_demand_products(limit: int = 10) -> str:
    """
    Identify products with the highest recent sales demand.

    Args:
        limit: Number of top products to return.
    """

    if not 1 <= limit <= 20:
        return "limit must be between 1 and 20."

    df = pd.read_csv(SALES_FILE)

    df["date"] = pd.to_datetime(df["date"])

    latest_date = df["date"].max()

    recent = df[
        df["date"] > latest_date - pd.Timedelta(days=30)
    ]

    result = (
        recent.groupby("product_id")["quantity_sold"]
        .sum()
        .sort_values(ascending=False)
        .head(limit)
        .reset_index()
    )

    return dataframe_to_json(
        result.to_dict(orient="records")
    )


# ==================================================
# INVENTORY INTELLIGENCE TOOLS
# ==================================================

@tool
def get_inventory_summary() -> str:
    """
    Retrieve overall inventory statistics.

    Returns total products, critical products,
    and products requiring replenishment.
    """

    df = pd.read_csv(INVENTORY_FILE)

    required = [
        "product_id",
        "inventory_status",
        "replenishment_required"
    ]

    missing = [
        col for col in required
        if col not in df.columns
    ]

    if missing:
        return f"Missing inventory columns: {missing}"

    critical = df[
        df["inventory_status"] == "CRITICAL"
    ]

    reorder = df[
        df["replenishment_required"]
        .astype(str)
        .str.lower()
        .isin(["true", "1", "yes"])
    ]

    result = {

        "total_products": int(len(df)),

        "critical_products": int(len(critical)),

        "products_requiring_replenishment": int(len(reorder)),

        "critical_product_ids":
            critical["product_id"].astype(str).tolist(),

        "reorder_product_ids":
            reorder["product_id"].astype(str).tolist()

    }

    return dataframe_to_json(result)


@tool
def get_critical_products(limit: int = 20) -> str:
    """
    Retrieve products classified as CRITICAL.

    Args:
        limit: Maximum number of products to return.
    """

    if not 1 <= limit <= 50:
        return "limit must be between 1 and 50."

    df = pd.read_csv(INVENTORY_FILE)

    critical = df[
        df["inventory_status"] == "CRITICAL"
    ]

    return dataframe_to_json(
        critical.head(limit).to_dict(orient="records")
    )


@tool
def get_inventory_product_details(product_id: str) -> str:
    """
    Retrieve inventory information for a specific product.

    Args:
        product_id: Product identifier, such as P004.
    """

    df = pd.read_csv(INVENTORY_FILE)

    product = df[
        df["product_id"].astype(str) == str(product_id)
    ]

    if product.empty:

        return f"Product {product_id} not found."

    return dataframe_to_json(
        product.iloc[0].to_dict()
    )


# ==================================================
# SUPPLIER INTELLIGENCE TOOLS
# ==================================================

@tool
def get_supplier_summary() -> str:
    """
    Retrieve overall supplier performance statistics.

    Returns supplier categories and average supplier score.
    """

    df = pd.read_csv(SUPPLIER_FILE)

    required = [
        "supplier_id",
        "supplier_score",
        "supplier_category"
    ]

    missing = [
        col for col in required
        if col not in df.columns
    ]

    if missing:
        return f"Missing supplier columns: {missing}"

    category_counts = (
        df["supplier_category"]
        .value_counts()
        .to_dict()
    )

    result = {

        "total_suppliers": int(len(df)),

        "average_supplier_score": round(
            float(df["supplier_score"].mean()),
            2
        ),

        "supplier_categories": category_counts,

        "high_risk_suppliers": (
            df[
                df["supplier_category"] == "HIGH_RISK"
            ]["supplier_id"]
            .astype(str)
            .tolist()
        )

    }

    return dataframe_to_json(result)


@tool
def get_supplier_details(supplier_id: str) -> str:
    """
    Retrieve detailed performance information for a supplier.

    Args:
        supplier_id: Supplier identifier, such as S010.
    """

    df = pd.read_csv(SUPPLIER_FILE)

    supplier = df[
        df["supplier_id"].astype(str) == str(supplier_id)
    ]

    if supplier.empty:

        return f"Supplier {supplier_id} not found."

    return dataframe_to_json(
        supplier.iloc[0].to_dict()
    )


@tool
def get_lowest_scoring_suppliers(limit: int = 5) -> str:
    """
    Identify suppliers with the lowest performance scores.

    Args:
        limit: Number of suppliers to return.
    """

    if not 1 <= limit <= 15:
        return "limit must be between 1 and 15."

    df = pd.read_csv(SUPPLIER_FILE)

    result = (
        df.sort_values(
            by="supplier_score",
            ascending=True
        )
        .head(limit)
    )

    return dataframe_to_json(
        result.to_dict(orient="records")
    )


# ==================================================
# TOOL COLLECTIONS
# ==================================================

DEMAND_TOOLS = [

    get_demand_trends,

    get_top_demand_products

]


INVENTORY_TOOLS = [

    get_inventory_summary,

    get_critical_products,

    get_inventory_product_details

]


SUPPLIER_TOOLS = [

    get_supplier_summary,

    get_supplier_details,

    get_lowest_scoring_suppliers

]