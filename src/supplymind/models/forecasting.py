import pandas as pd
import numpy as np

from pathlib import Path

from xgboost import XGBRegressor

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error
)


BASE_DIR = Path(__file__).resolve().parents[3]

DATA_DIR = BASE_DIR / "data" / "raw"


def load_sales():

    df = pd.read_csv(DATA_DIR / "sales.csv")

    df["date"] = pd.to_datetime(df["date"])

    return df


def create_features(df):

    df = df.copy()

    df["day"] = df["date"].dt.day

    df["month"] = df["date"].dt.month

    df["dayofweek"] = df["date"].dt.dayofweek

    df["lag_1"] = (
        df.groupby("product_id")["quantity_sold"]
        .shift(1)
    )

    df["lag_7"] = (
        df.groupby("product_id")["quantity_sold"]
        .shift(7)
    )

    df["rolling_mean_7"] = (
        df.groupby("product_id")["quantity_sold"]
        .transform(
            lambda x: x.shift(1).rolling(7).mean()
        )
    )

    df["rolling_mean_30"] = (
        df.groupby("product_id")["quantity_sold"]
        .transform(
            lambda x: x.shift(1).rolling(30).mean()
        )
    )

    return df.dropna()


def train_model():

    df = load_sales()

    df = create_features(df)

    features = [

        "day",

        "month",

        "dayofweek",

        "lag_1",

        "lag_7",

        "rolling_mean_7",

        "rolling_mean_30"

    ]

    X = df[features]

    y = df["quantity_sold"]

    # Time-based split

    split_date = df["date"].quantile(0.8)

    train_mask = df["date"] <= split_date

    test_mask = df["date"] > split_date

    X_train = X[train_mask]

    X_test = X[test_mask]

    y_train = y[train_mask]

    y_test = y[test_mask]

    model = XGBRegressor(

        n_estimators=300,

        max_depth=6,

        learning_rate=0.05,

        objective="reg:squarederror",

        random_state=42

    )

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    mae = mean_absolute_error(
        y_test, predictions
    )

    rmse = np.sqrt(
        mean_squared_error(y_test, predictions)
    )

    print("MODEL EVALUATION")

    print("MAE:", mae)

    print("RMSE:", rmse)

    return model


if __name__ == "__main__":

    model = train_model()