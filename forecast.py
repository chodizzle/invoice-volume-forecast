"""
invoice-volume-forecast
-----------------------
Forecasts daily document intake volume 60 days forward using Facebook Prophet.

Usage:
    python forecast.py                        # uses data/sample_data.csv
    python forecast.py path/to/your_data.csv  # uses your own export

Input CSV: two columns — ds (YYYY-MM-DD), y (daily count)
Outputs:
    - forecast.csv        : 60-day forward projection with actuals joined
    - forecast_plot.png   : chart of actuals + forecast + confidence interval
    - MAPE printed to stdout
"""

import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from prophet import Prophet
from datetime import timedelta


def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["ds"])
    df = df.sort_values("ds").reset_index(drop=True)
    return df


def build_model() -> Prophet:
    model = Prophet(
        seasonality_mode="multiplicative",
        seasonality_prior_scale=15,
    )
    model.add_seasonality(name="quarterly", period=365.25 / 4, fourier_order=15)
    model.add_country_holidays(country_name="US")
    return model


def compute_mape(actuals: pd.Series, predictions: pd.Series) -> float:
    mask = actuals > 0
    return float(np.abs((actuals[mask] - predictions[mask]) / actuals[mask]).mean() * 100)


def run(data_path: str = "data/sample_data.csv") -> None:
    df = load_data(data_path)
    current_date = df["ds"].max()
    forecast_days = 60

    model = build_model()
    model.fit(df)

    # Forward forecast
    future = model.make_future_dataframe(periods=forecast_days)
    forecast = model.predict(future)[["ds", "yhat", "yhat_lower", "yhat_upper"]]
    forecast = forecast.set_index("ds")

    # Join predictions with actuals (last 45 days + forward 60)
    fva = forecast.join(df.set_index("ds"), how="left").reset_index()
    fva = fva[fva["ds"] > (current_date - timedelta(days=45))]
    fva = fva.rename(columns={"yhat": "projection", "y": "actual"})

    # MAPE on training data
    historical = model.predict(df)[["ds", "yhat"]]
    mape_df = pd.merge(df[["ds", "y"]], historical, on="ds", how="inner")
    mape = compute_mape(mape_df["y"], mape_df["yhat"])
    print(f"Training MAPE: {mape:.2f}%")

    # Save forecast table
    fva.to_csv("forecast.csv", index=False)
    print("Saved: forecast.csv")

    # Plot
    fig, ax = plt.subplots(figsize=(14, 5))

    actuals = fva[fva["actual"].notna()]
    future_only = fva[fva["actual"].isna()]

    ax.plot(actuals["ds"], actuals["actual"], color="#2c7bb6", linewidth=1.5, label="Actual")
    ax.plot(fva["ds"], fva["projection"], color="#d7191c", linewidth=1.5, linestyle="--", label="Forecast")
    ax.fill_between(
        future_only["ds"],
        future_only["yhat_lower"],
        future_only["yhat_upper"],
        alpha=0.15,
        color="#d7191c",
        label="90% CI",
    )
    ax.axvline(current_date, color="gray", linestyle=":", linewidth=1, label="Today")

    ax.set_title("Daily Document Volume — 60-Day Forecast", fontsize=13)
    ax.set_xlabel("Date")
    ax.set_ylabel("Documents")
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.tight_layout()
    fig.savefig("forecast_plot.png", dpi=150)
    print("Saved: forecast_plot.png")


if __name__ == "__main__":
    data_path = sys.argv[1] if len(sys.argv) > 1 else "data/sample_data.csv"
    run(data_path)
