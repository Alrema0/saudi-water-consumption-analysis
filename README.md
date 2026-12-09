# Saudi Arabia Municipal Water Use: Regional Analysis and Forecast Backtest

How much water does each person use per day in each of Saudi Arabia's 13 regions, how has it changed, and can a simple model predict it?

I combined official per-capita figures for 2009–2018 with the 2022 figures, loaded them into a SQLite database, answered the business questions in SQL, and used Python to clean the series, test four forecasting methods against what really happened in 2022, and estimate where water savings would matter most.

![Regions](outputs/figures/01_regions_small_multiples.png)

## Key findings

1. **Riyadh and the Eastern Region were above the national figure every year from 2009 to 2018.** In 2018 the Eastern Region used 368 litres per person per day and Riyadh 348, against 278 for the Kingdom.
2. **Half of any saving comes from two regions.** If every region cut per-capita use by 10% from its 2022 level, the Kingdom would save about **351 million m³ a year**. Riyadh and the Eastern Region alone would account for **50%** of that, because they combine high use with 43% of the population.
3. **The southern regions grew fastest.** Jazan grew 16.9% a year from 2009 to 2018, Al-Bahah 13.6% and Najran 11.0%, from very low starting levels (36–57 litres). Over the same period the Eastern Region was flat (−0.4% a year).
4. **The data has three suspicious single-year values.** Al-Qassim 2017 (124, between 244 and 326), Al-Jouf 2017 (149, between 242 and 253) and Jazan 2015 (136, between 76 and 108). I flag them in SQL and replace them with the average of their neighbours before forecasting.
5. **A trend model did not beat "use the last value".** Predicting 2022 from 2009–2018 data, the last value gave a population-weighted error of **10.5%**, a linear trend 10.7% and a robust trend 11.0%. The large regions were predictable (Riyadh 1.4% off, Al-Qassim 1.2%, Eastern 4.5%). The small regions were not (Al-Jouf 43%, Al-Bahah 42%).
6. **Agriculture uses about 82% of fresh water.** Municipal use is about 13%, but it grew steadily, from 2,284 to 3,392 million m³ between 2010 and 2018 (about 5% a year).

## Forecast backtest

Ten yearly points per region is very little data, so instead of fitting a complex model I asked a practical question: *if I had made a forecast in 2018, which simple rule would have been closest in 2022?*

| Method | MAE (litres) | MAPE | Population-weighted MAPE | Regions within ±10% |
|---|---|---|---|---|
| Last value (2018) | 39.2 | 16.7% | **10.5%** | 6 of 13 |
| Linear trend (OLS) | 38.2 | 16.7% | 10.7% | 5 of 13 |
| Robust trend (Theil–Sen) | 41.9 | 18.0% | 11.0% | 5 of 13 |
| Average of 2016–2018 | 44.2 | 18.5% | 12.2% | 3 of 13 |

![Backtest](outputs/figures/04_backtest_2022.png)

**What this means in practice:** for planning at the national level, a simple model works well because the big regions are stable. For small regions a point forecast is not reliable, so plans there should use a range, not a single number.

## Data

| File | What it is | Source |
|---|---|---|
| `per_capita_by_region_2009_2018.csv` | Litres per person per day, 13 regions + Kingdom | GASTAT, *Per Capita Water Consumption in Saudi Regions 2009–2018* (data from the Ministry of Environment, Water & Agriculture) — [PDF](https://www.stats.gov.sa/sites/default/files/per_capita_water_consumption_in_saudi_regions_during_the_period_2009-2018.pdf) |
| `per_capita_by_region_2022.csv` | Litres per person per day in 2022 | MEWA *Statistical Yearly Book 2022*, as tabulated in Alzahrani & Tawfik (2025), *Water* 17(8):1156 — [article](https://www.mdpi.com/2073-4441/17/8/1156) |
| `consumption_by_sector_2010_2018.csv` | Fresh water use by sector, million m³ | GASTAT, *The Quantity and Percentage of Fresh Water Consumption by Sector* — [PDF](https://www.stats.gov.sa/sites/default/files/The%20Quantity%20and%20The%20Percentage%20Of%20Fresh%20Water%202018%20EN.pdf) |
| `population_share_2022.csv` | Share of population by region | GASTAT Census 2022 (total 32,175,224), via the same article |

**Consistency checks**

- The 2010 regional values in the 2022 source match the GASTAT table exactly for all 13 regions, so the two sources use the same regional series.
- Using 2022 per-capita figures × population, I estimate total municipal use at about 3,513 million m³. MEWA reports 3,511 million m³ for 2022.

## Method

```
raw CSVs ──► build_db.py ──► SQLite (tidy tables)
                                │
                                ├─► sql/analysis.sql  (growth, gaps, volatility, anomalies, sector shares)
                                │
                                └─► forecast.py ──► backtest vs 2022
                                       │
                                       └─► figures.py ──► charts, savings scenario, web_data.json
```

- **SQL** (`sql/analysis.sql`): compound annual growth, gap to national figure, year-over-year volatility with window functions (`LAG`, `LEAD`, `SUM() OVER`), anomaly detection, sector shares.
- **Anomaly rule**: a value is flagged when it is more than 35% away from the average of the year before and after, while those two years are within 35% of each other.
- **Forecasting** (`src/forecast.py`): four methods fitted per region on cleaned 2009–2018 data, scored against 2022 with MAE, MAPE and population-weighted MAPE.
- **Scenario** (`src/figures.py`): volume = litres per person × population × 365. Saving = 10% of that volume.

## Limitations

- The national (Kingdom) 2022 figure is not compared, because the 2022 source gives a different national 2010 value (272 vs 231 in GASTAT). Only the regional series are confirmed to match.
- There is no data for 2019–2021 in this project, so the backtest jumps four years.
- These are municipal network figures. In some regions many households rely on water tanks or private wells, which this measure does not fully capture, so low values in the south may partly reflect coverage, not lower use.
- Population shares are for 2022 and are applied to 2022 figures only.

## Run it

```bash
pip install -r requirements.txt
python src/build_db.py
python src/run_sql.py
python src/forecast.py
python src/figures.py
```

Results are written to `outputs/tables/` (CSV) and `outputs/figures/` (PNG).

## Structure

```
data/raw/            source data as CSV
sql/analysis.sql     analysis queries
src/                 Python pipeline
outputs/tables/      query and model results
outputs/figures/     charts
```

---
Reema Alfaifi · [LinkedIn](https://www.linkedin.com/in/reema-a-46611a230) · [Portfolio](https://reema-portfolio-chi.vercel.app)
