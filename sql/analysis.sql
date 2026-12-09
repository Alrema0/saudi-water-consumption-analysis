-- Saudi Arabia municipal water use: analysis queries (SQLite)
-- Each query is separated by a line starting with "-- name:" so src/run_sql.py can run them one by one.

-- name: growth_2009_2018
-- Which regions grew fastest? Compound annual growth rate of per-capita use, 2009 -> 2018.
SELECT
    r.region_en,
    s.lpcd                                                    AS lpcd_2009,
    e.lpcd                                                    AS lpcd_2018,
    e.lpcd - s.lpcd                                           AS change_lpcd,
    ROUND((POWER(1.0 * e.lpcd / s.lpcd, 1.0 / 9) - 1) * 100, 1) AS cagr_pct
FROM regions r
JOIN per_capita s ON s.region_en = r.region_en AND s.year = 2009
JOIN per_capita e ON e.region_en = r.region_en AND e.year = 2018
WHERE r.region_en <> 'Kingdom'
ORDER BY cagr_pct DESC;

-- name: gap_to_national_2018
-- How far is each region from the national figure, and how much of the population lives there?
SELECT
    p.region_en,
    p.lpcd                                         AS lpcd_2018,
    k.lpcd                                         AS kingdom_2018,
    ROUND(100.0 * (p.lpcd - k.lpcd) / k.lpcd, 1)   AS gap_pct,
    r.population_share_2022_pct
FROM per_capita p
JOIN per_capita k ON k.region_en = 'Kingdom' AND k.year = p.year
JOIN regions r    ON r.region_en = p.region_en
WHERE p.year = 2018 AND p.region_en <> 'Kingdom'
ORDER BY gap_pct DESC;

-- name: volatility
-- How stable is each series? Standard deviation of year-over-year % change (SQLite has no STDEV, so compute it).
WITH yoy AS (
    SELECT
        region_en,
        year,
        100.0 * (lpcd - LAG(lpcd) OVER (PARTITION BY region_en ORDER BY year))
              / LAG(lpcd) OVER (PARTITION BY region_en ORDER BY year) AS pct
    FROM per_capita
),
stats AS (
    SELECT region_en, AVG(pct) AS mean_pct, AVG(pct * pct) AS mean_sq, MAX(ABS(pct)) AS max_abs
    FROM yoy WHERE pct IS NOT NULL
    GROUP BY region_en
)
SELECT
    region_en,
    ROUND(mean_pct, 1)                            AS avg_yoy_pct,
    ROUND(SQRT(mean_sq - mean_pct * mean_pct), 1) AS std_yoy_pct,
    ROUND(max_abs, 1)                             AS max_abs_yoy_pct
FROM stats
ORDER BY std_yoy_pct DESC;

-- name: suspected_anomalies
-- Single-year spikes or dips: the value is far from both neighbours while the neighbours agree with each other.
WITH w AS (
    SELECT
        region_en, year, lpcd,
        LAG(lpcd)  OVER (PARTITION BY region_en ORDER BY year) AS prev_lpcd,
        LEAD(lpcd) OVER (PARTITION BY region_en ORDER BY year) AS next_lpcd
    FROM per_capita
)
SELECT
    region_en, year, prev_lpcd, lpcd, next_lpcd,
    ROUND(100.0 * (lpcd - (prev_lpcd + next_lpcd) / 2.0) / ((prev_lpcd + next_lpcd) / 2.0), 1) AS dev_from_neighbours_pct
FROM w
WHERE prev_lpcd IS NOT NULL AND next_lpcd IS NOT NULL
  AND ABS(lpcd - (prev_lpcd + next_lpcd) / 2.0) / ((prev_lpcd + next_lpcd) / 2.0) > 0.35
  AND ABS(prev_lpcd - next_lpcd) / ((prev_lpcd + next_lpcd) / 2.0) < 0.35
ORDER BY ABS(dev_from_neighbours_pct) DESC;

-- name: always_above_national
-- Regions above the national figure in every year 2009-2018.
SELECT p.region_en, COUNT(*) AS years_above
FROM per_capita p
JOIN per_capita k ON k.region_en = 'Kingdom' AND k.year = p.year
WHERE p.region_en <> 'Kingdom' AND p.lpcd > k.lpcd
GROUP BY p.region_en
HAVING COUNT(*) = 10
ORDER BY p.region_en;

-- name: sector_share
-- Share of total freshwater use by sector, and municipal growth.
SELECT
    year,
    sector,
    million_m3,
    ROUND(100.0 * million_m3 / SUM(million_m3) OVER (PARTITION BY year), 1) AS share_pct
FROM sector_consumption
ORDER BY year, million_m3 DESC;

-- name: change_2018_2022
-- What happened after 2018? Compare with the 2022 figures.
SELECT
    p.region_en,
    p.lpcd                                         AS lpcd_2018,
    n.lpcd                                         AS lpcd_2022,
    n.lpcd - p.lpcd                                AS change_lpcd,
    ROUND(100.0 * (n.lpcd - p.lpcd) / p.lpcd, 1)   AS change_pct
FROM per_capita p
JOIN per_capita_2022 n ON n.region_en = p.region_en
WHERE p.year = 2018
ORDER BY change_pct DESC;
