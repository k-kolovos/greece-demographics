#!/usr/bin/env python3
"""
Rebuild every dataset in data/ from the source SQLite DB + the Eurostat API.

Usage:
    python3 scripts/build_datasets.py

Requires: eurostat.db in the working directory
    (download: https://www.pistats.gr/data/eurostat.db)
Outputs:  data/*.csv  (6 files feeding the Tableau dashboard)

Author: Konstantinos Kolovos
"""
import csv
import json
import os
import re
import sqlite3
import urllib.request

DB = 'eurostat.db'
OUT = 'data/'
os.makedirs(OUT, exist_ok=True)
con = sqlite3.connect(DB)
cur = con.cursor()


# ------------------------------------------------------------------ helpers
def eurostat(dataset, **params):
    """Fetch a Eurostat dataset as JSON-stat via the dissemination API."""
    q = '&'.join(f'{k}={v}' for k, v in params.items())
    url = (f'https://ec.europa.eu/eurostat/api/dissemination/statistics/'
           f'1.0/data/{dataset}?format=JSON&lang=en&{q}')
    return json.load(urllib.request.urlopen(url, timeout=60))


def indic_series(d, code):
    """Extract one indic_de series ({year: value}) from a JSON-stat response."""
    dim = d['dimension']
    T = d['size'][d['id'].index('time')]
    base = dim['indic_de']['category']['index'][code] * T
    return {int(y): d['value'].get(str(base + ti))
            for y, ti in dim['time']['category']['index'].items()}


# ------------------------------------------------- 1. national flows 1960+
g = eurostat('demo_gind', geo='EL')
births, deaths, natgrow, migr = (indic_series(g, c) for c in
                                 ('LBIRTH', 'DEATH', 'NATGROW', 'CNMIGRAT'))
with open(OUT + 'chart1_national_1960_2024.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['Year', 'Births', 'Deaths', 'Natural_Change', 'Net_Migration'])
    for y in sorted(births):
        if births[y] is not None or deaths.get(y) is not None:
            w.writerow([y, births.get(y), deaths.get(y),
                        natgrow.get(y), migr.get(y)])

# ------------------------------- 2. births vs deaths join (validation set)
rows = cur.execute('''
    SELECT b.Year, CAST(b.TOTAL AS INT), CAST(d.Total AS INT),
           CAST(b.TOTAL - d.Total AS INT)
    FROM estat_Births_By_Mothers_Citizenship b
    JOIN estat_National_1Y d
      ON d.year = b.Year AND d.geo = b.geo AND d.type = 'Deaths'
    WHERE b.geo = 'EL' ORDER BY b.Year''').fetchall()
with open(OUT + 'chart1_births_vs_deaths_EL.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['Year', 'Births', 'Deaths', 'Natural_Change'])
    w.writerows(rows)

# ------------------------------------- 3. births by mother's citizenship
rows = cur.execute('''
    SELECT Year, CAST(NAT AS INT), CAST(FOR AS INT), CAST(TOTAL AS INT)
    FROM estat_Births_By_Mothers_Citizenship
    WHERE geo = 'EL' ORDER BY Year''').fetchall()
with open(OUT + 'chart2_births_citizenship.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['Year', 'Origin', 'Births', 'FOR_Share_Pct'])
    for y, nat, fo, tot in rows:
        share = round(fo * 100.0 / tot, 2)
        w.writerow([y, 'Ελληνίδα μητέρα', nat, share])
        w.writerow([y, 'Αλλοδαπή μητέρα', fo, share])

# ------------------------------------------- 4. regional 65+ share panel
q = '''SELECT p.geo, n.Local_Name, n.Latin_Name, p.Year,
              CAST(p.Total AS INT),
              CAST(p.Y65_69+p.Y70_74+p.Y75_79+p.Y80_84+p.Y85_89+p.Y_OPEN AS INT),
              ROUND((p.Y65_69+p.Y70_74+p.Y75_79+p.Y80_84+p.Y85_89+p.Y_OPEN)
                    * 100.0 / p.Total, 2)
       FROM estat_Regional_5Y p JOIN Nut_Names n ON p.geo = n.geo
       WHERE p.type = 'Population' AND p.geo LIKE 'EL%'
         AND p.Total > 0 AND p.Y65_69 >= 0          -- -1 placeholder filter
       ORDER BY p.geo, p.Year'''
with open(OUT + 'chart3_regional_65plus.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['geo', 'Local_Name', 'Latin_Name', 'NUTS_Level',
                'Year', 'Population', 'Pop65plus', 'Pct65plus'])
    for r in cur.execute(q):
        w.writerow([r[0], r[1], r[2], len(r[0]) - 2, *r[3:]])

# ---------------------------------- 5. decade change by prefecture (NUTS3)
q = '''SELECT p.geo, n.Local_Name, n.Latin_Name, p.Year,
              ROUND((p.Y65_69+p.Y70_74+p.Y75_79+p.Y80_84+p.Y85_89+p.Y_OPEN)
                    * 100.0 / p.Total, 2)
       FROM estat_Regional_5Y p JOIN Nut_Names n ON p.geo = n.geo
       WHERE p.type = 'Population' AND p.geo LIKE 'EL%' AND LENGTH(p.geo) = 5
         AND p.Year IN (2014, 2015, 2025) AND p.Total > 0 AND p.Y65_69 >= 0'''
data, names = {}, {}
for geo, ln, lat, yr, pct in cur.execute(q):
    data.setdefault(geo, {})[yr] = pct
    names[geo] = (ln, lat)
rows = []
for geo, d in data.items():
    if 2015 in d and 2025 in d:
        ch15 = round(d[2025] - d[2015], 2)
        pc15 = round(ch15 * 100.0 / d[2015], 1)
        ch14 = round(d[2025] - d[2014], 2) if 2014 in d else None
        rows.append([geo, names[geo][0], names[geo][1],
                     d.get(2014), d[2015], d[2025], ch15, pc15, ch14])
rows.sort(key=lambda r: -r[7])
with open(OUT + 'chart6_regional_change.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['geo', 'Local_Name', 'Latin_Name', 'Pct_2014', 'Pct_2015',
                'Pct_2025', 'Change_points_2015_2025',
                'Change_pct_2015_2025', 'Change_points_2014_2025'])
    w.writerows(rows)

# --------------------- 6. national indicators (TFR, rates, median age, OADR)
cols = [r[1] for r in cur.execute('PRAGMA table_info(estat_National_1Y)')]
single = [c for c in cols if re.fullmatch(r'Y\d{2}', c)] + ['YGE100']
prow = cur.execute(
    f"SELECT year, {','.join(single)} FROM estat_National_1Y "
    f"WHERE geo='EL' AND type='Population' ORDER BY year").fetchall()


def age_stats(row):
    """Median age (with within-year interpolation) and old-age dependency."""
    ages = [(i, row[1 + i] or 0) for i in range(101)]
    tot = sum(v for _, v in ages)
    half, cum, med = tot / 2.0, 0, None
    for a, v in ages:
        prev = cum
        cum += v
        if cum >= half and med is None:
            med = a + (half - prev) / v if v else a
    work = sum(v for a, v in ages if 15 <= a <= 64)
    old = sum(v for a, v in ages if a >= 65)
    return round(med, 1), round(old * 100.0 / work, 1)


med_dep = {r[0]: age_stats(r) for r in prow}
fd = eurostat('demo_find', geo='EL', indic_de='TOTFERRT')
tfr = {int(y): fd['value'].get(str(i))
       for y, i in fd['dimension']['time']['category']['index'].items()}
br, dr, ng = (indic_series(g, c) for c in ('GBIRTHRT', 'GDEATHRT', 'NATGROWRT'))
with open(OUT + 'chart_national_indicators.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['Year', 'TFR', 'Birth_Rate', 'Death_Rate',
                'NatChange_Rate', 'Median_Age', 'OldAge_Dependency'])
    for y in sorted(set(med_dep) | set(tfr)):
        m = med_dep.get(y, (None, None))
        w.writerow([y, tfr.get(y), br.get(y), dr.get(y), ng.get(y), m[0], m[1]])

print('Done:', sorted(os.listdir(OUT)))
