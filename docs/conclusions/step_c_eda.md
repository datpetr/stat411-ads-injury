# Step C conclusion: exploratory data analysis

Status: done (2 December 2026), before any imputation. Notebook: `notebooks/step_c_eda.ipynb`. Code: `src/04_eda.py`, `src/eda_tools.py`. Tables: `reports/tables/04_*.csv`. Figures: `reports/figures/04_*`.

## Objective
Describe each variable, and find which ones are linked to injury, so that step D can test the questions and the models can use the right variables.

## What was done
| # | Step | Method | Why |
|---|---|---|---|
| 1 | Outcome | Injury share with a Wilson 95% interval. | Shows the class imbalance. |
| 2 | Categorical variables | Counts and shares. | Finds rare levels. |
| 3 | Numeric variables | Mean, SD, quartiles, skewness; histograms. | Shows shape and skew. |
| 4 | Numeric against injury | Group summaries; box plots with jitter. | First look at differences. |
| 5 | Numeric against numeric | Spearman correlation matrix; scatter plots. | Skewed data and a spike at 0 make Pearson unsuitable. |
| 6 | Categorical against injury | Injury rate with Wilson interval, chi-square, Cramér's V, odds ratios, mosaic plot. | Course measures of association. |
| 7 | Possible confounders | Chi-square of company and year against injury; Cramér's V between categorical predictors. | Company concentrates the data. |

Records with unknown injury (28) are left out of every comparison with injury. Records with a missing value of a variable are left out of that variable's test. No value was filled in.

## Definitions
- Skewness: 0 means symmetric, positive means a long right tail.
- Spearman correlation: the correlation of ranks; it needs no normal data.
- Chi-square test: compares the observed counts in a table with the counts expected if the two variables were unrelated.
- Cramér's V: effect size of a chi-square test, from 0 (no link) to 1 (perfect link). For a variable and a yes/no outcome it is the square root of chi-square divided by the number of records.
- Odds ratio (OR): how many times larger the odds of injury are in one group than in the reference group. 1 means no difference.
- Wilson interval: a 95% confidence interval for a share that works for small counts.
- Permutation p-value: the chi-square statistic is recomputed after shuffling injury 10,000 times (seed 411); the p-value is the share of shuffles at least as extreme. It does not need large expected counts.
- Mosaic plot: column width shows the size of a group, and the colored part of the column shows the share with injury.
- Jitter: small random shifts of points so that equal values do not hide each other.

## Results

### Outcome
**Observation:** 178 of 1,716 records with known status report an injury.
**Statistical evidence:** 10.4% (95% interval 9.0% to 11.9%).
**Conclusion:** Imbalanced classes (about 1 injury to 9 non-injury). Accuracy alone is not useful.

### Categorical variables, counts
**Observation:** Light vehicle as crash partner 69%, street 69%, operator type "None" 83.9%, Waymo 82.6% (1,441 of 1,744). Within ODD: 1,727 Yes, 2 No, 15 missing.
**Conclusion:** Several levels are tiny (1 unpaved road, 1 "Making U-Turn", 4 "Entering Traffic"). They need grouping. Within ODD carries no information.

### Numeric variables
**Observation:** Speed is 0 for 51.5% of records, up to 65 mph. 92.6% of model years are 2024 or later. Hour has the fewest records at 3 to 5 am (22 to 30 per hour) and the most from noon to 4 pm (up to 116 at 3 pm). Contact area counts are mostly 1.
**Statistical evidence:** Skewness: speed 2.43, model year -2.18, ADS contact areas 6.01, partner contact areas 0.10, hour -0.32, month -0.13.
**Conclusion:** Speed, model year and the ADS contact count are far from normal. Rank-based methods are safer.

### Numeric variables against injury
Each variable is grouped into bands (speed: 0, 1-10, 11-25, over 25 mph; hour: 0-5, 6-11, 12-17, 18-23; model year: 2023 or earlier, 2024, 2025 or later; contact areas: 0-1 and 2 or more for the ADS vehicle, 0, 1 and 2 or more for the partner). Means and medians alone hide the shape, because the variables are skewed or have few distinct values.

**Observation:** Speed, hour and model year show little pattern: injury rates between 8% and 14%, near the overall 10.4%. The number of contact areas is different: with 2 or more ADS contact areas, 23% of records have an injury (21 of 90), against 10% with 0 or 1; with 2 or more partner contact areas, 36% (20 of 56), against 9% to 10%. Among the 832 moving records the median speed is 9 mph without injury and 11 mph with injury; the median hour is 13 and 14.
**Statistical evidence:** ADS 2 or more: 23.3% (95% interval 15.8% to 33.1%); partner 2 or more: 35.7% (24.5% to 48.8%). Within crashes with a light vehicle as partner the link remains: 37.0% (20 of 54) against 10.7% for ADS areas, and 35.4% (17 of 48) against 11.0% for partner areas. Model year 2023 or earlier 14.2% (9.2% to 21.3%) against 2025 or later 8.5% (5.6% to 12.6%). Descriptive comparisons, not tests. Means by group: ADS contact areas 1.17 and 1.05, partner 1.02 and 0.87, hour 13.26 and 12.75, speed 6.74 and 6.26, model year 2023.76 and 2024.02.
**Conclusion:** More than one contact area goes with a clearly higher injury rate, and this is not only an effect of the crash partner. Speed, hour and model year show no clear pattern. Step D tests both.

### Correlations
**Observation:** Spearman correlations among the numeric variables are small except speed and partner contact areas (-0.36). With injury: ADS contact areas 0.10, partner contact areas 0.08, model year -0.04, hour 0.03, month 0.02, speed 0.00.
**Statistical evidence:** The largest correlation with injury, 0.10, explains about 1% of the rank variation. It is low because most records have exactly one contact area; the injury link sits in the small group with 2 or more. 264 records have no partner contact area; 87% of them have a fixed-object or other/unknown partner; their mean speed is 13.6 mph against 5.0 mph (medians 9 and 0).
**Conclusion:** The negative speed link has a simple reason (object crashes at higher speed, no partner contact). No pair has |r| above 0.7, so no multicollinearity problem among the numeric variables.

### Crash partner against injury
**Observation:** Injury rate: vulnerable road user 48.8% (21 of 43), light vehicle 11.9% (142 of 1,189), fixed object or animal 5.6% (7 of 124), heavy vehicle 3.2% (7 of 221), other or unknown 0.7% (1 of 139).
**Statistical evidence:** Chi-square 100.8, df 4, p < 0.0001, permutation p = 0.0001, Cramér's V = 0.24. Odds ratios against light vehicle: vulnerable road user 7.04 (95% CI 3.77 to 13.12), heavy vehicle 0.24 (0.11 to 0.52), fixed object or animal 0.44 (0.20 to 0.97), other or unknown 0.05 (0.01 to 0.39).
**Conclusion:** Crash partner is the strongest variable. An association, not a cause.

### Road type, vehicle movement, operator type against injury
**Observation:** Parking lots: 1.4% (2 of 146), against street 11.2% and intersection 11.6%. Lane or road departure 4 of 11 and backing 0 of 28 are too small to judge. Operator types are near the overall rate.
**Statistical evidence:** Road type: chi-square 15.1, df 6, p = 0.019, permutation p = 0.042, V = 0.09; parking lot against street OR 0.11 (0.03 to 0.45). Vehicle movement: chi-square 17.1, df 13, p = 0.19, permutation p = 0.21, V = 0.10. Operator type: chi-square 4.7, df 4, p = 0.32, permutation p = 0.25, V = 0.05. For these three variables 40% to 50% of the cells have expected counts below 5.
**Conclusion:** Road type has a weak link driven by parking lots. Vehicle movement and operator type show no clear link.

### Company, year and links between predictors
**Observation:** Injury rate is 10.6% for Waymo and 9.2% for others; 11.0% in 2025 and 10.1% in 2026.
**Statistical evidence:** Company: chi-square 0.51, p = 0.48, V = 0.02. Year: chi-square 0.37, p = 0.54, V = 0.01. Cramér's V between operator type and company is 0.65; among the other categorical variables 0.08 to 0.25.
**Conclusion:** Company and year are not related to injury, so they do not look like confounders of the main findings. Operator type mostly shows which company reported.

## Hypotheses for step D
1. Injury share differs by crash partner (chi-square, plus a test of vulnerable road user against others).
2. Parking lots have a lower injury share than other road types.
3. Records with 2 or more contact areas (ADS vehicle, partner) have a higher injury share than records with 0 or 1 (chi-square or Fisher test on the bands; also within light-vehicle partners).
4. Model year is lower in injury crashes (rank test).
5. Speed and hour do not differ (rank test).

## Decisions for the model
- Crash partner: keep. Group "Other/unknown" with care, because it almost never has an injury.
- Road type: group into street, intersection, parking (lot and garage) and other.
- Vehicle movement: group rare levels (for example stopped or parked, straight, turning, other).
- Operator type: probably drop; it mostly measures the company.
- Within ODD: drop.
- Contact areas: use "2 or more" indicators (or the counts); the link is in the tail.
- Speed: zero flag plus the positive part; hour and model year: probably weak.
- Numeric variables: use rank-based or transformed versions.
- These are proposals; the student decides.

## Limitations
- The comparisons use 178 injury records; small groups (vulnerable road users 43, lane departure 11) have wide intervals.
- With many small cells the chi-square p-values are rough; permutation p-values were computed as a check.
- No test here controls for other variables. A link may disappear once variables are combined in a model.
- Reports are not a random sample of crashes (see the reporting rules), so the links apply to reported crashes only.
- Interactive plots were not made; the plots are static.
- 16 records with contradictory speed and movement are included.

## About the figures
The first versions (a 6-panel box plot, four rate panels on different scales, a mosaic with tiny labels) were hard to read, so they were redesigned (2 December 2026): bands with counts on top and rates below (`04_numeric_bands`), one bar chart of rates with counts on the bars (`04_rates_by_circumstance`), a mosaic with readable labels and a legend, and box plots with jitter only where they are readable (speed above 0 and hour). The redesign also showed the contact-area link, which the box plots had hidden.

## Likely oral questions
1. Why Spearman and not Pearson? Speed and the contact counts are skewed and speed has a spike at 0.
2. What does Cramér's V = 0.24 mean? A weak to moderate link between crash partner and injury; a chi-square p-value alone does not give size.
3. What does an odds ratio of 7.04 mean? The odds of injury with a vulnerable road user are 7 times those with a light vehicle.
4. Why a permutation p-value too? Many cells have expected counts below 5, so the chi-square approximation is rough.
5. Why is the speed correlation with partner contact areas negative? Crashes with objects have no partner contact and happen at higher speed.
6. Are company and year confounders? Not here: neither is related to injury.
7. Why not use within ODD? Only 2 of 1,729 known answers are not "Yes".
8. Spearman with injury is only 0.10 for contact areas, yet the injury rate is 23% to 36% for 2 or more areas. Why? Most records have one contact area, so ranks barely change; the link is in the small group with 2 or more.
9. Why group numeric variables into bands? To show the shape and the injury rate directly; box plots are not readable for counts and years. The bands are descriptive; the models use the original variables or indicators.
