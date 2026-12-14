import pandas as pd

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[3]

DATA_DIR = BASE_DIR / "data" / "raw"


def load_datasets():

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

    warehouses = pd.read_csv(
        DATA_DIR / "warehouses.csv"
    )

    return {

        "products": products,

        "sales": sales,

        "inventory": inventory,

        "suppliers": suppliers,

        "warehouses": warehouses

    }


if __name__ == "__main__":

    data = load_datasets()

    for name, df in data.items():

        print(f"\n{name.upper()}")

        print(df.head())

        print("Shape:", df.shape)

        print("Missing values:")

        print(df.isnull().sum())