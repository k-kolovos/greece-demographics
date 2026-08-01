-- =====================================================================
-- Greece's Demographic Decline — tested SQL queries (SQLite)
-- Source DB: https://www.pistats.gr/data/eurostat.db
-- Tables: estat_National_1Y (Deaths 1960-2024, Population 1961-2025,
--         single year of age), estat_Regional_5Y (Population/Deaths by
--         NUTS region, 5-year age bands, 2014-2025),
--         estat_Births_By_Mothers_Citizenship (national, 2007-2024),
--         Nut_Names (NUTS code -> region names), Country_Names
--
-- Known data quality issue: when detailed age data are missing for a
-- year/region, age columns hold -1 (placeholder) while Total stays
-- valid. Always filter age-based queries with  Y65_69 >= 0  (or the
-- relevant column).
-- =====================================================================


-- ---------------------------------------------------------------
-- 0. What types exist in the national 1-year table, and what year
--    coverage? (First exploration step — revealed there is NO
--    'Births' type here; national births live in the citizenship
--    table, 2007+.)
-- ---------------------------------------------------------------
SELECT type, MIN(year), MAX(year), COUNT(*)
FROM estat_National_1Y
WHERE geo = 'EL'
GROUP BY type;


-- ---------------------------------------------------------------
-- 1. Births vs deaths, national, 2007-2024
--    (join across two tables; feeds chart1_births_vs_deaths_EL.csv)
-- ---------------------------------------------------------------
SELECT b.Year,
       CAST(b.TOTAL AS INTEGER)           AS Births,
       CAST(d.Total AS INTEGER)           AS Deaths,
       CAST(b.TOTAL - d.Total AS INTEGER) AS Natural_Change
FROM estat_Births_By_Mothers_Citizenship b
JOIN estat_National_1Y d
  ON d.year = b.Year AND d.geo = b.geo AND d.type = 'Deaths'
WHERE b.geo = 'EL'
ORDER BY b.Year;


-- ---------------------------------------------------------------
-- 2. Deaths by region and year
-- ---------------------------------------------------------------
SELECT r.geo, n.Local_Name, r.Year, r.Total
FROM estat_Regional_5Y r
JOIN Nut_Names n ON r.geo = n.geo
WHERE r.type = 'Deaths' AND r.geo LIKE 'EL%' AND r.Total > 0
ORDER BY n.Local_Name, r.Year;


-- ---------------------------------------------------------------
-- 3. Deaths per 1000 inhabitants (self-join Deaths x Population)
-- ---------------------------------------------------------------
SELECT d.geo, n.Local_Name, d.Year,
       CAST(d.Total AS INTEGER)                    AS Deaths,
       CAST(p.Total AS INTEGER)                    AS Population,
       ROUND(d.Total * 1000.0 / p.Total, 2)        AS Deaths_per_1000
FROM estat_Regional_5Y d
JOIN estat_Regional_5Y p ON d.geo = p.geo AND d.Year = p.Year
JOIN Nut_Names n         ON d.geo = n.geo
WHERE d.type = 'Deaths' AND p.type = 'Population'
  AND d.geo LIKE 'EL%' AND d.Total > 0 AND p.Total > 0
ORDER BY n.Local_Name, d.Year;


-- ---------------------------------------------------------------
-- 4. Share of population aged 65+ by region and year
--    (core ageing indicator; note the -1 placeholder filter)
-- ---------------------------------------------------------------
SELECT p.geo, n.Local_Name, p.Year,
       CAST(p.Total AS INTEGER) AS Population,
       CAST(p.Y65_69 + p.Y70_74 + p.Y75_79 + p.Y80_84 + p.Y85_89 + p.Y_OPEN
            AS INTEGER)         AS Pop_65plus,
       ROUND((p.Y65_69 + p.Y70_74 + p.Y75_79 + p.Y80_84 + p.Y85_89 + p.Y_OPEN)
             * 100.0 / p.Total, 2) AS Pct_65plus
FROM estat_Regional_5Y p
JOIN Nut_Names n ON p.geo = n.geo
WHERE p.type = 'Population' AND p.geo LIKE 'EL%'
  AND p.Total > 0 AND p.Y65_69 >= 0
ORDER BY n.Local_Name, p.Year;


-- ---------------------------------------------------------------
-- 5. Decade change in 65+ share by prefecture (NUTS 3), 2015 vs 2025
--    (headline regional finding: West Attica +26.8%, Dodecanese
--    +26.4%, Kastoria +26.2%; Lesvos/Limnos the sole decline, -7.1%)
-- ---------------------------------------------------------------
SELECT e2025.geo, n.Local_Name,
       e2015.Pct_65plus AS Pct_2015,
       e2025.Pct_65plus AS Pct_2025,
       ROUND(e2025.Pct_65plus - e2015.Pct_65plus, 2)                    AS Change_points,
       ROUND((e2025.Pct_65plus - e2015.Pct_65plus) * 100.0
             / e2015.Pct_65plus, 1)                                     AS Change_pct
FROM
  (SELECT geo, ROUND((Y65_69+Y70_74+Y75_79+Y80_84+Y85_89+Y_OPEN)*100.0/Total, 2) AS Pct_65plus
   FROM estat_Regional_5Y
   WHERE type='Population' AND Year=2015 AND geo LIKE 'EL%'
     AND LENGTH(geo)=5 AND Total>0 AND Y65_69>=0) e2015
JOIN
  (SELECT geo, ROUND((Y65_69+Y70_74+Y75_79+Y80_84+Y85_89+Y_OPEN)*100.0/Total, 2) AS Pct_65plus
   FROM estat_Regional_5Y
   WHERE type='Population' AND Year=2025 AND geo LIKE 'EL%'
     AND LENGTH(geo)=5 AND Total>0 AND Y65_69>=0) e2025
  ON e2015.geo = e2025.geo
JOIN Nut_Names n ON e2025.geo = n.geo
ORDER BY Change_pct DESC;


-- ---------------------------------------------------------------
-- 6. Old-age dependency ratio, national, from 5-year bands
--    (used to cross-validate the Python computation from
--    single-year-of-age data: both give 37.4 for 1.1.2025)
-- ---------------------------------------------------------------
SELECT Year,
       ROUND((Y65_69+Y70_74+Y75_79+Y80_84+Y85_89+Y_OPEN) * 100.0 /
             (Y15_19+Y20_24+Y25_29+Y30_34+Y35_39+Y40_44+Y45_49+Y50_54+Y55_59+Y60_64), 1)
         AS OldAge_Dependency
FROM estat_Regional_5Y
WHERE geo = 'EL' AND type = 'Population' AND Total > 0 AND Y65_69 >= 0
ORDER BY Year;


-- ---------------------------------------------------------------
-- 7. Data quality check: years with invalid totals or placeholder
--    ages in the national Deaths series (returns 0 rows — clean)
-- ---------------------------------------------------------------
SELECT year, Total, Y00
FROM estat_National_1Y
WHERE geo = 'EL' AND type = 'Deaths'
  AND (Total <= 0 OR Y00 < 0)
ORDER BY year;
