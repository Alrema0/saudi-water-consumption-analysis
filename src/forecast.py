"""Backtest simple forecasting methods: train on 2009-2018, predict 2022, compare with the 2022 figures.

The point is not a fancy model. Ten yearly points per region is very little data, so the
question is which simple rule would have predicted 2022 best, and how wrong it would have been.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
TABLES = ROOT / "outputs" / "tables"

TRAIN_YEARS = np.arange(2009, 2019)
TARGET_YEAR = 2022


def clean_series(values: np.ndarray, anomalies: set[int]) -> np.ndarray:
    """Replace flagged single-year spikes/dips with the mean of their two neighbours."""
    out = values.astype(float).copy()
    for year in anomalies:
        i = int(year - TRAIN_YEARS[0])
        out[i] = (out[i - 1] + out[i + 1]) / 2
    return out


def predict(y: np.ndarray) -> dict[str, float]:
    x = TRAIN_YEARS
    ols = np.polyfit(x, y, 1)
    ts_slope, ts_intercept, _, _ = stats.theilslopes(y, x)
    return {
        "Last value (2018)": y[-1],
        "Average of 2016-2018": y[-3:].mean(),
        "Linear trend (OLS)": np.polyval(ols, TARGET_YEAR),
        "Robust trend (Theil-Sen)": ts_intercept + ts_slope * TARGET_YEAR,
    }


def main():
    wide = pd.read_csv(RAW / "per_capita_by_region_2009_2018.csv")
    actual = pd.read_csv(RAW / "per_capita_by_region_2022.csv").set_index("region_en")["lpcd_2022"]
    pop = pd.read_csv(RAW / "population_share_2022.csv").set_index("region_en")["population_share_pct"]
    anomalies = pd.read_csv(TABLES / "suspected_anomalies.csv")

    rows = []
    for _, r in wide[wide.region_en != "Kingdom"].iterrows():
        region = r.region_en
        raw = r[[str(y) for y in TRAIN_YEARS]].to_numpy(dtype=float)
        flagged = set(anomalies.loc[anomalies.region_en == region, "year"])
        y = clean_series(raw, flagged)
        for method, pred in predict(y).items():
            rows.append({
                "region_en": region,
                "method": method,
                "forecast_2022": round(float(pred), 1),
                "actual_2022": float(actual[region]),
                "population_share_pct": float(pop[region]),
            })

    bt = pd.DataFrame(rows)
    bt["abs_error"] = (bt.forecast_2022 - bt.actual_2022).abs()
    bt["abs_pct_error"] = 100 * bt.abs_error / bt.actual_2022
    bt.to_csv(TABLES / "backtest_2022_by_region.csv", index=False)

    def summarise(g):
        return pd.Series({
            "MAE_lpcd": g.abs_error.mean(),
            "MAPE_pct": g.abs_pct_error.mean(),
            "pop_weighted_MAPE_pct": np.average(g.abs_pct_error, weights=g.population_share_pct),
            "regions_within_10pct": int((g.abs_pct_error <= 10).sum()),
        })

    summary = bt.groupby("method").apply(summarise, include_groups=False).round(1)
    summary = summary.sort_values("pop_weighted_MAPE_pct")
    summary.to_csv(TABLES / "backtest_2022_summary.csv")
    print(summary.to_string())

    best = summary.index[0]
    print(f"\nBest by population-weighted MAPE: {best}")
    print(bt[bt.method == best].sort_values("abs_pct_error", ascending=False)
          [["region_en", "forecast_2022", "actual_2022", "abs_pct_error"]].round(1).to_string(index=False))

    (TABLES / "backtest_best_method.json").write_text(json.dumps({"best_method": best}))


if __name__ == "__main__":
    main()
