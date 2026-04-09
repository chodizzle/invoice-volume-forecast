# Invoice Volume Forecast

Forecasts daily document intake volume 60 days forward using Facebook Prophet, with tuned seasonality for weekly and quarterly cycles and US holiday effects.

Built to answer: *how many documents will we process on any given day next quarter, and where are the peaks and troughs?*

## What it does

Takes a daily time series of document counts (exported via SQL) and produces a 60-day forward forecast with confidence intervals.

1. **SQL query** — pulls 540 days of daily volume, filtering to active channels and statuses
2. **Prophet model** — fits multiplicative seasonality with custom quarterly component and US holidays
3. **Outputs** — a joined actuals-vs-projection table (CSV) and a forecast chart (PNG)

## Results

Run on ~18 months of daily volume data:

- Strong weekly seasonality (Monday–Friday spikes, weekend trough) captured cleanly by Prophet's defaults
- Quarterly component (`fourier_order=15`) meaningfully improved fit on months with mid-quarter volume swings
- US holiday suppression reduced overforecast on major holidays from ~30% error to near-zero
- MAPE computed against training history; model monitored against a rolling 90-day holdout before being used for planning

## What I learned

### Multiplicative vs additive seasonality

The volume on a busy Tuesday is roughly *proportional* to baseline, not a fixed additive lift — seasonal swings scaled with overall volume growth. Switching from additive (Prophet's default) to multiplicative mode materially improved fit across the board, particularly for peak-day accuracy.

### Quarterly seasonality isn't built in

Prophet ships with daily, weekly, and yearly seasonality. Quarterly billing and operational cycles drove real volume patterns that none of those captured. Adding a custom quarterly component with `fourier_order=15` reduced residuals on end-of-quarter spikes, which are operationally the most important days to get right.

### Holiday logic matters more than you'd expect

Prophet's `add_country_holidays` doesn't just suppress Christmas — it handles a long tail of federal holidays where volume drops to near-zero. Without it, the model would confidently forecast median volume on days that are effectively shutdowns, creating large, avoidable errors in downstream planning.

### The holdout is the only honest signal

Training MAPE looks great. It always does. The useful number is MAPE on a rolling 90-day holdout (`df_fit = df[df['ds'] <= training_cutoff].copy()`, commented out in the production version). Running the model on unseen data before promoting it to planning caught two cases where the model was overfitting to anomalous volume spikes from one-time events.

## Stack

- Python, [Facebook Prophet](https://facebook.github.io/prophet/)
- Pandas, NumPy — data prep and MAPE calculation
- Matplotlib — forecast visualization
- SQL (Sisense/Periscope) — data extraction

## Setup

```bash
pip install -r requirements.txt
```

Run with sample data:

```bash
python forecast.py
```

Or pass your own CSV export (must have `ds` and `y` columns):

```bash
python forecast.py path/to/your_data.csv
```

Outputs `forecast.csv` and `forecast_plot.png` in the working directory.

## Notes

- `query.sql` uses `[created_date:ist]::date` — Sisense/Periscope timezone syntax. See the comment in that file for BigQuery, Snowflake, and PostgreSQL equivalents.
- The `channel NOT IN (...)` and `status != 4` filters are placeholder values matching generic intake channel exclusions. Replace with whatever filtering your data requires.
- `data/sample_data.csv` is a 15-day excerpt included for running the script out of the box. Replace with a full export for meaningful forecasts — Prophet needs at least a few months of history to fit seasonality reliably.
- For production use, uncomment the `training_cutoff` line in `forecast.py` and evaluate MAPE on the holdout before trusting the forward projection.
