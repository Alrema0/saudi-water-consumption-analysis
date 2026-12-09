# Saudi water use per person, by region

Saudi Arabia is one of the driest countries in the world, so I wanted to look at the public numbers myself: how much water does one person use per day in each region of Saudi Arabia, how did it change over the years, and could you have predicted it?

I put the official tables into a SQLite database, did most of the analysis in SQL, and used Python for the forecasting part and the charts.

![Regions](outputs/figures/01_regions_small_multiples.png)

## What I found

Riyadh and the Eastern Region were above the national average in every single year from 2009 to 2018. In 2018 the Eastern Region was at 368 litres per person per day and Riyadh at 348, while the national figure was 278.

Because these two regions also have a lot of people (close to half the population), they matter most for savings. I tried a simple scenario: if every region used 10% less per person than in 2022, the country would save around 350 million m³ a year, and about half of that would come from Riyadh and the Eastern Region alone.

The fastest growth was in the south. Jazan went from 36 to 147 litres between 2009 and 2018, Al-Bahah from 57 to 180 and Najran from 56 to 143. They started very low, so part of this is probably more homes being connected to the network, not just people using more water. The Eastern Region barely moved over the same years.

Some values in the official data look wrong. Al-Qassim drops to 124 in 2017 and goes back to 326 in 2018. Al-Jouf does something similar in 2017, and Jazan has a jump in 2015. I wrote a SQL rule to catch values like these and replaced them with the average of the year before and after before doing any forecasting.

Agriculture uses most of the fresh water in the country (around 82% in 2018). Municipal use is about 13%, but it kept growing every year, from about 2.3 billion m³ in 2010 to 3.4 billion in 2018.

## Could 2022 have been predicted?

I only have 10 yearly values per region, which isn't enough for anything complicated. So I asked a simpler question: if I had made a forecast in 2018 using a few basic methods, which one would have been closest to the real 2022 numbers?

| Method | Average error (weighted by population) | Regions under 10% error |
|---|---|---|
| Last known value (2018) | about 10% | 6 of 13 |
| Linear trend | about 11% | 5 of 13 |
| Theil-Sen trend | about 11% | 5 of 13 |
| Average of 2016-2018 | about 12% | 3 of 13 |

(Exact numbers for every region are in `outputs/tables/`.)

I expected the trend models to do better. They didn't. Just taking the 2018 value was as good as anything else.

The bigger regions were easy to predict: Riyadh, Al-Qassim and the Eastern Region were all less than 5% off. The small regions were all over the place, with Al-Jouf and Al-Bahah more than 40% off. So for the country as a whole a simple forecast is fine, but for the small regions I'd plan with a range instead of one number.

![Backtest](outputs/figures/04_backtest_2022.png)

## Data

| File | Description | Source |
|---|---|---|
| `per_capita_by_region_2009_2018.csv` | Litres per person per day, 13 regions + national | [GASTAT, Per Capita Water Consumption in Saudi Regions 2009-2018](https://www.stats.gov.sa/sites/default/files/per_capita_water_consumption_in_saudi_regions_during_the_period_2009-2018.pdf) |
| `per_capita_by_region_2022.csv` | Litres per person per day, 2022 | MEWA Statistical Yearbook 2022, from the table in [Alzahrani & Tawfik (2025)](https://www.mdpi.com/2073-4441/17/8/1156) |
| `consumption_by_sector_2010_2018.csv` | Fresh water use by sector (million m³) | [GASTAT, Fresh Water Consumption by Sector](https://www.stats.gov.sa/sites/default/files/The%20Quantity%20and%20The%20Percentage%20Of%20Fresh%20Water%202018%20EN.pdf) |
| `population_share_2022.csv` | Population share by region | GASTAT Census 2022 (total 32,175,224) |

Two things I checked to make sure the sources fit together:
- The 2010 values in the 2022 source are exactly the same as GASTAT's for all 13 regions, so it's the same series.
- When I multiply the 2022 per-person numbers by population, I get about 3.5 billion m³ in total, which is almost exactly the ministry's figure for 2022.

## How it works

1. `src/build_db.py` loads the CSV files into SQLite.
2. `sql/analysis.sql` has the queries: growth per region, gap to the national figure, how much each region jumps around year to year, the anomaly check, and sector shares. Most of it uses window functions (`LAG`, `LEAD`, `SUM() OVER`).
3. `src/forecast.py` cleans the flagged values, fits the four methods on 2009-2018 and compares them with 2022.
4. `src/figures.py` makes the charts and the savings scenario.

The anomaly rule: a value gets flagged if it's more than 35% away from the average of the years around it, while those two years are close to each other (within 35%).

## Limitations

- I don't have 2019-2021, so the forecast test skips straight from 2018 to 2022.
- These numbers only cover water from the municipal network. In some regions a lot of households use water tanks or wells, so low numbers in the south might be about coverage more than actual use.
- I didn't compare the national 2022 figure, because the 2022 source has a different national value for 2010 (272 vs 231). The regional numbers match, the national one doesn't.

## Running it

```bash
pip install -r requirements.txt
python src/build_db.py
python src/run_sql.py
python src/forecast.py
python src/figures.py
```

Tables go to `outputs/tables/` and charts to `outputs/figures/`.

---
Reema Alfaifi · [LinkedIn](https://www.linkedin.com/in/reema-a-46611a230) · [Portfolio](https://reema-portfolio-chi.vercel.app)
