# STAT 411 term project guidelines (official)

Pasted by the student on 26 November 2026. **This is the main reference.** Where it differs
from [project_brief.md](project_brief.md) (the prompt written for the AI), this file wins.

Middle East Technical University, Department of Statistics, Fall 2026-2027.
STAT 411 Statistical Data Mining: Term Project Guidelines

## 1. Project aim

Apply the complete data mining pipeline, from raw data cleaning to advanced statistical
modeling and unsupervised learning, to a real-world dataset. Demonstrate mastery of
techniques covered in the course.

## 2. Dataset requirements

- **Source:** each student selects their own dataset.
- **Size:** at least 200 observations and at least 10 variables.
- **Variable types:** at least 2 but no more than 5 qualitative (categorical) variables,
  plus a clear dependent (response) variable.
- **Missing data:** the dataset must contain missing values. If it does not, you must
  randomly create missingness in 5-10% of the data.
- **Restrictions:** avoid time series data; a date column in tabular data is allowed.
- **Approval:** send the link to your dataset to the instructor by **November 15, 2026**.

## 3. Report structure and methodology (min 5, max 8 pages)

Follow this structure, applying the techniques learned in class.

**A. Introduction and data source**
- Brief statement of the problem and aim.
- Description of variables and the dependent variable.

**B. Data cleaning and preprocessing**
- Tidy the data (duplicates, inconsistencies, etc.).
- Missing value analysis: analyze the missingness mechanism (MCAR/MAR/MNAR) and apply
  appropriate imputation (e.g. k-NN, model-based). Check whether the distribution of the
  feature changed after imputation. It must be very similar to the before-imputation case.

**C. Exploratory data analysis** (apply before imputation, to understand the missingness
mechanism)
- Univariate: descriptive statistics, histograms, box plots, distribution analysis, etc.
- Bivariate/multivariate. Continuous: correlation matrices and scatter plots. Categorical:
  measures of association from class (chi-square tests, odds ratios, Cramer's V).
- Visualization: advanced techniques (interactive plots if possible, or high-quality static
  plots such as mosaic plots or box plots with jitter).

**D. Confirmatory data analysis** for the questions raised in EDA
- All necessary statistical tests after validating the assumptions (paired t-test, ANOVA,
  or non-parametric versions).
- Use them to confirm what the visualizations show, e.g. "The grades of females are
  significantly higher than those of males (t-test, p-value<0.0001)."
- Be careful with parametric tests: all assumptions must be satisfied, and shown.

**E. Feature engineering and dimension reduction**
- Feature creation/transformation and selection (filter, wrapper or embedded). Add several
  EDA steps after creating features.
- PCA, and non-linear methods (t-SNE or UMAP) for visualization with hyperparameter tuning;
  compare the visualizations. Discuss the plausibility of using them as model features.

**F. Statistical modeling (prediction/classification)**
- Setup: train/test split with a specific seed; cross-validation; handle data leakage.
- Model selection by the dependent variable. Continuous: linear regression with assumption
  checks. Categorical: logistic regression (binary, multinomial or ordinal); check specific
  assumptions (e.g. linearity of log-odds) and apply remedies if not met. No other machine
  learning algorithms (topic of STAT 433).
- Regularization: Ridge, Lasso and Elastic Net with hyperparameter tuning.
- **Imbalanced data (crucial):** if the target is imbalanced, apply SMOTE, ROSE or
  cost-sensitive learning, and compare balanced against imbalanced models.

**G. Model evaluation and conclusion**
- Compare all models (base vs regularized vs balanced).
- Apply statistical models only: with all features, after feature selection and after
  dimension reduction, and compare. Compare the best linear model found (original, feature
  selection or dimension reduction) with Lasso, Ridge and Elastic Net on several metrics.
- For imbalanced classification do not rely on accuracy alone: sensitivity, specificity,
  Kappa, ROC/AUC and F1-score.
- Interpret coefficients: are they logical, and do they agree with the EDA? Are the
  assumptions validated? Do not give performance metrics only.

## 4. Submission format

- Word or PDF, article format (Abstract, Intro, Methods, Results, Conclusion) in **IEEE
  conference paper format**. Colab or Markdown outputs are not allowed.
- **5 to 8 pages, Times New Roman, 12 pt.**
- Figures and tables numbered with captions. Table headings above tables; figure
  descriptions below figures.
- Submit on ODTUCLASS-Turnitin by **December 27, 2026, 11:59 p.m.**

**Note 1:** similarity index of 50% or more gives 0 points; 30% to 50% gives half points.

**Note 2:** if you use any AI tools, state which tool and for what purpose. Be honest and
use it responsibly.

**Note 3:** prepare it in a nice format so it can go on your GitHub page.
