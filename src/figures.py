"""Make the charts in outputs/figures and the scenario table, and export one JSON file for the web page."""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
TABLES = ROOT / "outputs" / "tables"
FIGS = ROOT / "outputs" / "figures"

POPULATION_2022 = 32_175_224  # GASTAT Census 2022
YEARS = list(range(2009, 2019))

BLUE, GREY, RED, ORANGE = "#1d4ed8", "#94a3b8", "#dc2626", "#f59e0b"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False,
    "axes.titleweight": "bold", "axes.titlesize": 11, "figure.dpi": 150,
})


def load():
    wide = pd.read_csv(RAW / "per_capita_by_region_2009_2018.csv")
    a2022 = pd.read_csv(RAW / "per_capita_by_region_2022.csv").set_index("region_en")["lpcd_2022"]
    pop = pd.read_csv(RAW / "population_share_2022.csv").set_index("region_en")["population_share_pct"]
    anomalies = pd.read_csv(TABLES / "suspected_anomalies.csv")
    sector = pd.read_csv(RAW / "consumption_by_sector_2010_2018.csv")
    backtest = pd.read_csv(TABLES / "backtest_2022_by_region.csv")
    return wide, a2022, pop, anomalies, sector, backtest


def fig_small_multiples(wide, a2022, anomalies):
    regions = wide[wide.region_en != "Kingdom"].sort_values("2018", ascending=False)
    kingdom = wide[wide.region_en == "Kingdom"][[str(y) for y in YEARS]].to_numpy()[0]
    fig, axes = plt.subplots(3, 5, figsize=(15, 8.5), sharex=True, sharey=True)
    for ax, (_, r) in zip(axes.flat, regions.iterrows()):
        y = r[[str(v) for v in YEARS]].to_numpy(dtype=float)
        ax.plot(YEARS, kingdom, color=GREY, lw=1, ls="--", label="Kingdom")
        ax.plot(YEARS, y, color=BLUE, lw=2, marker="o", ms=3, label="Region")
        ax.scatter([2022], [a2022[r.region_en]], color=ORANGE, zorder=5, s=28, label="2022")
        for _, a in anomalies[anomalies.region_en == r.region_en].iterrows():
            ax.scatter([a.year], [a.lpcd], facecolors="none", edgecolors=RED, s=110, lw=1.6, zorder=6)
        ax.set_title(r.region_en)
        ax.set_xticks([2010, 2014, 2018, 2022])
        ax.grid(axis="y", alpha=0.25)
    for ax in list(axes.flat)[len(regions):]:
        ax.axis("off")
    axes.flat[len(regions)].legend(*axes.flat[0].get_legend_handles_labels(), loc="center", frameon=False)
    axes.flat[len(regions)].text(0.5, 0.15, "red circle = suspected data anomaly", ha="center",
                                 transform=axes.flat[len(regions)].transAxes, color=RED, fontsize=9)
    fig.supylabel("Litres per person per day")
    fig.suptitle("Per-capita municipal water use by region, 2009-2018 and 2022", fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIGS / "01_regions_small_multiples.png")
    plt.close(fig)


def fig_gap(wide, pop):
    d = wide[wide.region_en != "Kingdom"][["region_en", "2018"]].copy()
    k = int(wide.loc[wide.region_en == "Kingdom", "2018"].iloc[0])
    d = d.sort_values("2018")
    fig, ax = plt.subplots(figsize=(8, 5.5))
    colors = [BLUE if v > k else GREY for v in d["2018"]]
    ax.barh(d.region_en, d["2018"], color=colors)
    ax.axvline(k, color="black", lw=1, ls="--")
    ax.text(k + 4, -0.9, f"Kingdom {k}", fontsize=9)
    for i, (reg, v) in enumerate(zip(d.region_en, d["2018"])):
        ax.text(v + 4, i, f"{v}  ({pop[reg]:.1f}% of 2022 pop.)", va="center", fontsize=8, color="#334155",
                bbox=dict(facecolor="white", edgecolor="none", pad=0.5))
    ax.set_xlabel("Litres per person per day (2018)")
    ax.set_title("Four regions sit above the national figure in 2018")
    ax.set_xlim(0, 470)
    fig.tight_layout()
    fig.savefig(FIGS / "02_gap_to_national_2018.png")
    plt.close(fig)


def fig_sector(sector):
    s = sector.set_index("sector")
    years = [int(c) for c in s.columns]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    bottom = np.zeros(len(years))
    for name, color in [("Agricultural", "#cbd5e1"), ("Municipal", BLUE), ("Industrial", ORANGE)]:
        vals = s.loc[name].to_numpy(dtype=float) / 1000
        ax.bar(years, vals, bottom=bottom, color=color, label=name)
        bottom += vals
    ax.set_ylabel("Billion m³ per year")
    ax.set_title("Agriculture uses about 82% of fresh water; municipal about 13%")
    ax.legend(frameon=False, ncols=3, loc="upper left")
    fig.tight_layout()
    fig.savefig(FIGS / "03_sector_consumption.png")
    plt.close(fig)


def fig_backtest(backtest):
    best = json.loads((TABLES / "backtest_best_method.json").read_text())["best_method"]
    b = backtest[backtest.method == best]
    fig, ax = plt.subplots(figsize=(6.2, 6))
    lim = (100, 380)
    ax.plot(lim, lim, color=GREY, ls="--", lw=1)
    ax.fill_between(lim, [v * 0.9 for v in lim], [v * 1.1 for v in lim], color=GREY, alpha=0.15, label="within ±10%")
    ax.scatter(b.forecast_2022, b.actual_2022, s=b.population_share_pct * 25, color=BLUE, alpha=0.75)
    for _, r in b.iterrows():
        offset = (-48, 10) if r.region_en == "Riyadh" else (5, 3)
        ax.annotate(r.region_en, (r.forecast_2022, r.actual_2022), fontsize=8, xytext=offset, textcoords="offset points")
    ax.set_xlim(lim); ax.set_ylim(lim)
    ax.set_xlabel(f"Forecast for 2022 ({best})")
    ax.set_ylabel("Reported 2022 value")
    ax.set_title("Backtest: big regions predictable, small regions not\n(bubble size = population share)")
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(FIGS / "04_backtest_2022.png")
    plt.close(fig)


def scenario_table(a2022, pop):
    """Water saved per year if each region cut per-capita use by 10% from its 2022 level."""
    d = pd.DataFrame({"lpcd_2022": a2022, "population_share_pct": pop})
    d["population_2022"] = (d.population_share_pct / 100 * POPULATION_2022).round()
    d["volume_million_m3"] = d.lpcd_2022 * d.population_2022 * 365 / 1e9
    d["saving_10pct_million_m3"] = d.volume_million_m3 * 0.10
    d = d.sort_values("saving_10pct_million_m3", ascending=False).round(1)
    d.to_csv(TABLES / "scenario_10pct_saving.csv", index_label="region_en")
    return d


def export_json(wide, a2022, pop, anomalies, sector, backtest, scenario):
    summary = pd.read_csv(TABLES / "backtest_2022_summary.csv")
    best = json.loads((TABLES / "backtest_best_method.json").read_text())["best_method"]
    data = {
        "years": YEARS,
        "regions": [
            {
                "id": r.region_en,
                "ar": r.region_ar,
                "series": [int(r[str(y)]) for y in YEARS],
                "lpcd2022": int(a2022[r.region_en]) if r.region_en in a2022 else None,
                "popShare": float(pop[r.region_en]) if r.region_en in pop else None,
                "anomalyYears": anomalies.loc[anomalies.region_en == r.region_en, "year"].astype(int).tolist(),
            }
            for _, r in wide.iterrows()
        ],
        "sector": {
            "years": [int(c) for c in sector.columns[1:]],
            **{row.sector: [int(v) for v in row.iloc[1:]] for _, row in sector.iterrows()},
        },
        "backtest": {
            "bestMethod": best,
            "summary": summary.to_dict(orient="records"),
            "byRegion": backtest[backtest.method == best][["region_en", "forecast_2022", "actual_2022", "abs_pct_error"]]
            .round(1).to_dict(orient="records"),
        },
        "population2022": POPULATION_2022,
        "volume2022": scenario[["volume_million_m3"]].reset_index().rename(columns={"index": "region_en"}).to_dict(orient="records"),
    }
    (ROOT / "outputs" / "web_data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def main():
    FIGS.mkdir(parents=True, exist_ok=True)
    wide, a2022, pop, anomalies, sector, backtest = load()
    fig_small_multiples(wide, a2022, anomalies)
    fig_gap(wide, pop)
    fig_sector(sector)
    fig_backtest(backtest)
    scenario = scenario_table(a2022, pop)
    print(scenario.to_string())
    print("Total 10% saving (million m3/yr):", round(scenario.saving_10pct_million_m3.sum(), 1))
    print("Riyadh + Eastern share of that:",
          round(100 * scenario.loc[["Riyadh", "Eastern Region"], "saving_10pct_million_m3"].sum()
                / scenario.saving_10pct_million_m3.sum(), 1), "%")
    export_json(wide, a2022, pop, anomalies, sector, backtest, scenario)


if __name__ == "__main__":
    main()
