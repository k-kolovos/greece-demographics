# Greece's Demographic Decline, 1960–2025

Data analysis project exploring 65 years of Greek demographic data: births, deaths, fertility, migration, and the geography of population ageing.

**📊 Interactive dashboard:** [Tableau Public](https://public.tableau.com/views/GreecesDemographicDecline19602025/Demographics_GR)
**Article (Greek):** [LinkedIn](https://www.linkedin.com/pulse/το-δημογραφικό-της-ελλάδας-μια-ανάλυση-των-τελευταίων-kolovos-aeusf/)

— Konstantinos Kolovos · Mathematician (NTUA) · MSc Business Analytics (AUEB)

---

## Overview

Greece has recorded a negative natural population balance for 14 consecutive years. This project traces how the country got here — through the collapse of fertility in the 1980s, the migration wave that masked it for two decades, and the crisis that removed the mask — and maps how ageing is distributed geographically, down to prefecture (NUTS 3) level.

The analysis was built with **SQL (SQLite)** for data exploration, **Python** for ETL and derived indicators, and **Tableau Public** for visualisation.

## Key findings

**Deaths have permanently exceeded births since 2011.** The natural balance went from +96,676 (1960) to a record −64,000 (2022). The two curves first touched around 2000, briefly diverged during the 2004–2010 "mini-spring", and crossed for good in 2011.

**The root cause dates to 1981.** Total fertility fell below the replacement threshold of 2.1 children per woman in 1981 (2.09) and has never recovered — 44 consecutive years below replacement, with a historic low of 1.24 in 2024. The 1980s drop mirrors Spain, Italy and Portugal (the "second demographic transition" reaching Southern Europe).

**An echo effect is now compounding the decline.** The small birth cohorts of the 1980s–90s are today's small cohorts of potential mothers: fewer mothers × low fertility = even fewer births, with a ~30-year lag.

**Migration propped up births for two decades.** Between 1990 and 2010, births plateaued at 100–115k despite collapsing Greek fertility, sustained by the 1990s Balkan migration wave. In 2008, nearly 1 in 5 births (18.6%) was to a foreign mother; by 2024 this had fallen to 1 in 10 (10.3%) — partly a real decline (crisis-era outflows), partly reclassification after the 2010/2015 citizenship reforms.

**Ageing is fastest where you least expect it.** The most aged region *today* is Epirus (28.3% aged 65+), but over 2015–2025 the fastest *relative* ageing occurred in West Attica (+26.8%), the Dodecanese (+26.4%) and Kastoria (+26.2%) — rapid ageing now has an urban/peri-urban face. Stock ≠ flow.

**One exception: Lesvos/Limnos** — the only area whose 65+ share *fell* over the decade (−7.1%). Its curve is shaped entirely by migration events and statistical revisions: refugee inflows (2015–2020), the Moria fire and the 2021 census correction (2022 step-change), and renewed arrivals concentrated in ages 15–29 (2023–2025). A demographic seismograph of migration.

**The future has already been born.** Children born in 2018 (86,440) reached first-grade age in 2024; children born in 2024 (68,309) will reach it in 2030. A ~21% decline in the first-grade cohort within six years — arithmetic, not projection. This is the subject of the next project.

## Repository structure

```
├── README.md
├── data/                          # Final datasets feeding the Tableau dashboard
│   ├── chart1_national_1960_2024.csv      # Births, deaths, natural change, net migration (1960–2025)
│   ├── chart1_births_vs_deaths_EL.csv     # Births vs deaths join, 2007–2024 (cross-validation set)
│   ├── chart2_births_citizenship.csv      # Births by mother's citizenship, long format (2007–2024)
│   ├── chart3_regional_65plus.csv         # 65+ share by region & year, all NUTS levels (2014–2025)
│   ├── chart6_regional_change.csv         # Decade change in 65+ share by prefecture (2015→2025)
│   └── chart_national_indicators.csv      # TFR, crude rates, median age, old-age dependency (1960–2025)
├── sql/
│   └── queries.sql                # Tested SQLite queries used for exploration & extracts
├── scripts/
│   └── build_datasets.py          # Rebuilds every CSV from the source DB + Eurostat API
└── notes/
    └── progress-notes-el.md       # Working notes (Greek)
```

## Data sources

| Source | Dataset | Content | Coverage |
|---|---|---|---|
| Eurostat | [demo_gind](https://ec.europa.eu/eurostat/databrowser/product/page/demo_gind) | Births, deaths, natural change, net migration | 1960–2025 |
| Eurostat | [demo_find](https://ec.europa.eu/eurostat/databrowser/product/page/demo_find) | Total fertility rate | 1960–2024 |
| Eurostat | [demo_faczc](https://ec.europa.eu/eurostat/databrowser/product/page/DEMO_FACZC) | Births by mother's citizenship | 2007–2024 |
| Eurostat | [demo_r_pjangrp3](https://ec.europa.eu/eurostat/databrowser/product/page/demo_r_pjangrp3) | Regional population by 5-year age group (NUTS 3) | 2014–2025 |
| ELSTAT | Vital statistics | National births/deaths (via [pistats.gr](https://www.pistats.gr/demographics.html)) | 1932–2025 |

Regional and single-year-of-age tables were accessed through the SQLite database compiled by [pistats.gr](https://www.pistats.gr/) (~6 MB snapshot of the Eurostat tables above); national flow series and TFR were pulled directly from the Eurostat REST API. Births figures from the two routes were cross-validated and match exactly for 2007–2024.

## Methods

- **Exploration & extracts:** SQL on SQLite (joins, self-joins for deaths-per-1000, window-free cohort comparisons via CTE-style subqueries — see `sql/queries.sql`).
- **Derived indicators (Python):** median age computed from single-year-of-age population counts (cumulative sum to the 50th percentile with within-year interpolation); old-age dependency ratio (65+ / 15–64). These are not published ready-made at this granularity.
- **Validation:** every headline number was cross-checked against a second source or an independent query path before publication (e.g. dependency ratio 2025 computed independently from the 1-year and 5-year age tables).

## Data quality notes

Documented issues encountered and how they were handled:

- **Placeholder values:** regional age columns use `-1` when detailed ages are unavailable for a year/region while totals remain valid. All age-based queries filter on `Y65_69 >= 0`.
- **Missing year:** 2024 is absent from the regional population dataset (source gap); the national level covers it. Charts either exclude 2024 or note the gap.
- **Stock vs flow reference dates:** population is measured on 1 January, so "population 2025" describes end-2024; events (2015–16 refugee arrivals, Sept 2020 Moria fire) appear in the data with a lag.
- **Census rebasing:** intercensal population estimates absorbed errors silently until the Oct 2021 census corrected them in one step (visible as a 2022 discontinuity in Lesvos). Real outflows and statistical correction cannot be separated in that step.
- **Citizenship ≠ origin:** the post-2010 fall in foreign-mother births partly reflects naturalisations (2010/2015 citizenship laws) reclassifying mothers, not only real change.
- **Provisional data:** 2025 flow figures are provisional Eurostat estimates.

## Limitations & next steps

- The dashboard is narrative (long-form) rather than filter-driven; an interactive version with region selectors is a natural v2.
- An English version of the dashboard is planned.
- **Next project:** linking birth cohorts to school enrolment by region — first-grade cohorts to 2030 are already fully determined by recorded births. Feasibility of sources verified (Eurostat `educ_uoe_enrp06`: primary enrolment by NUTS 2, 2013–2024; ELSTAT education statistics: school units and teaching staff by region).

## Interpretive caveat

Causal interpretations (economic crisis → migrant outflows, second demographic transition, etc.) follow the demographic literature — diaNEOsis ([The Demographic Problem of Greece](https://www.dianeosis.org/2016/09/greece_demographic_crisis/), Kotzamanis 2016), Bank of Greece ([Economic Bulletin 43](https://www.bankofgreece.gr/Publications/oikodelt201607.pdf), Lazaretou 2016), Lesthaeghe & van de Kaa (1986) — and are presented as correlations consistent with that literature, not as causal proof derived from these data.
