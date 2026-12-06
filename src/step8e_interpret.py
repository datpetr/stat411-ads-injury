"""Step 8.5: interpretation of the coefficients and the table of assumptions (guideline G).

Coefficients come from the final fits of 8.2 (Ridge, Lasso, Elastic Net on Full; 5 imputed sets, averaged). Odds ratios per original unit
(dummy against its reference level, vehicle age per year) and per standard deviation of the column. Next to them: crude and Firth odds ratios
of step 7 and the matching test of step 5. No test record is used.
Tables 8e_coefficients.csv, 8e_assumptions.csv.
"""
import joblib
import numpy as np
import pandas as pd

from step6_tools import DATA, TABLES
from step7_tools import SETS, load, make_design

models = joblib.load(DATA / "step8_models.joblib")["models"]
train = load("train")[1]
cols = list(make_design(train, train, SETS["Full"])[0].columns)


def coef(name):
    """Mean over the 5 imputed sets of the per-unit coefficient and of the per-SD coefficient."""
    unit, sd = [], []
    for imp in range(1, 6):
        f = models[(name, imp)]
        b = f.m.coef_[0]
        unit.append(b / f.sc.scale_)
        sd.append(b)
    return np.mean(unit, axis=0), np.mean(sd, axis=0)


ridge_u, ridge_sd = coef("Ridge, Full")
lasso_u, _ = coef("Lasso, Full")
en_u, _ = coef("Elastic Net, Full")
lasso_zero = np.mean([models[("Lasso, Full", i)].m.coef_[0] == 0 for i in range(1, 6)], axis=0)
firth = pd.read_csv(TABLES / "7b_odds_ratios_firth.csv", index_col=0).query("set == 'Full'")
crude = pd.read_csv(TABLES / "7b_odds_ratios.csv", index_col=0).query("set == 'Full'")["crude OR (set 1)"]

STEP5 = {"partner_group": "Q1 partner: omnibus Holm < 0.001; vulnerable road user OR 6.7, heavy vehicle Holm 0.002, other/unknown Holm 0.001, fixed object Holm 0.11",
         "road_group": "Q3a road group Holm 0.009; Q3b parking lot Holm 0.001",
         "company_group": "operator and company confounded (no Simpson's paradox); step 5 treats company as confounder",
         "ads_2plus": "Q2a ADS contact 2+ Holm 0.002", "cp_2plus": "Q2b partner contact 2+ Holm < 0.001",
         "night": "Q3c night Holm 0.017; does not replicate in the archive (exploratory)", "vehicle_age": "Q4 model year Holm 0.036"}
LOGIC = {"partner_group=vulnerable road user": "Yes: pedestrians and cyclists have no protection. Agrees with the EDA (crude 12.6)",
         "partner_group=heavy vehicle": "Plausible but the reason is not in the data; agrees with the EDA (injury share lower than for light vehicles)",
         "partner_group=fixed object/animal": "Yes: small effect, not significant; EDA also not significant after Holm",
         "partner_group=other/unknown": "Caution: an unknown partner mixes unreported and minor events; small group (wide interval)",
         "road_group=intersection": "No effect, as in the EDA",
         "road_group=other": "Weak support (raw p 0.03), small group; the EDA crude OR 1.3 is lower, so treat as uncertain",
         "road_group=parking lot": "Yes: low speed. Agrees with the EDA; separation (1 injury in 125) so the estimate is uncertain",
         "company_group=Zoox": "Not a safety claim: crude OR 1.16 turns into 0.23 once partner and road type are held fixed (confounding, step 5)",
         "company_group=other": "No effect",
         "ads_2plus": "Yes: several contact areas mean a harder crash. Agrees with the EDA and Q2a",
         "cp_2plus": "Yes: same reason. Agrees with the EDA and Q2b",
         "night": "Positive sign as in the EDA, but the interval includes 1 and it did not replicate: exploratory",
         "vehicle_age": "Positive, small (per year); older vehicles belong to different fleets, so not a causal claim. Agrees with Q4"}
rows = []
for i, c in enumerate(cols):
    feat = c.split("=")[0]
    rows.append({"column": c, "crude OR (training set 1)": crude.get(c), "Firth OR": firth.loc[c, "OR"], "Firth low": firth.loc[c, "low"], "Firth high": firth.loc[c, "high"],
                 "Ridge OR per unit": np.exp(ridge_u[i]), "Ridge OR per SD": np.exp(ridge_sd[i]), "Lasso OR per unit": np.exp(lasso_u[i]),
                 "Lasso sets with coefficient 0": lasso_zero[i] * 5, "Elastic Net OR per unit": np.exp(en_u[i]),
                 "same direction in Firth, Ridge, Lasso, Elastic Net": bool(len({np.sign(np.log(firth.loc[c, "OR"])), np.sign(ridge_u[i]), np.sign(lasso_u[i] or ridge_u[i]), np.sign(en_u[i])}) == 1),
                 "step 5 test": STEP5[feat], "logical and consistent with the EDA?": LOGIC.get(c, LOGIC.get(feat))})
pd.DataFrame(rows).round(3).to_csv(TABLES / "8e_coefficients.csv", index=False)

ASSUMPTIONS = [
    ("Independence of records", "partly failed", "Durbin-Watson 1.93; runs test p 0.013 (Waymo 0.002); injury share drifts 12.5% to 7.5% to 12.9% over time", "Limitation; clustered errors as a check (step 5); intervals may be too narrow"),
    ("Linearity of the log-odds (vehicle age)", "held", "Box-Tidwell p 0.54; spline p 0.84; age bands p 0.81", "None needed"),
    ("No separation", "failed", "parking lot 1 injury in 125 records; plain fit diverges in 2 of 5 imputed sets", "Firth penalised likelihood (OR 0.09, interval 0.01 to 1.27); Ridge keeps it finite"),
    ("No collinearity", "held", "GVIF^(1/(2 df)) at most 1.19", "None needed"),
    ("No influential records", "held with a note", "largest Cook's distance 0.05; 4 injured records with DFBETAS above 0.5 move small cells", "Direction of every effect holds without them"),
    ("Model fit", "held", "deviance bootstrap p 0.38; Pearson 0.45; Hosmer-Lemeshow 0.72; Stukel 0.37; observed matches expected in all 23 levels", "Power is low with 142 events"),
    ("Enough events per column", "borderline", "10.9 injuries per column (Full); 6.8 for all candidates", "Penalised models for the larger set"),
    ("Calibration", "failed for plain fit", "slope 0.79 plain, 0.99 Ridge (CV); 0.67 on the test set", "Ridge; test risks still somewhat overconfident"),
    ("No data leakage", "held", "9 checks in code passed; imputation without the outcome; test set read once", "None needed"),
    ("Missing at random", "held as far as testable", "Little's MCAR test rejected (p < 0.001), cause: partner contact areas; 13 delta-adjustment scenarios change no conclusion", "MICE under MAR; MNAR cannot be tested"),
    ("Test assumptions (step 5)", "held after a check", "normality rejected in every group; CLT by simulation: 5.2% to 5.4% rejections under H0; unequal variances", "Welch t-test and Welch ANOVA; resampling cross-checks"),
    ("Test set representative", "held", "stratified split: 10.3% injured in training, 10.5% in test", "None needed")]
pd.DataFrame(ASSUMPTIONS, columns=["assumption", "result", "evidence", "what we did"]).to_csv(TABLES / "8e_assumptions.csv", index=False)
print(pd.DataFrame(rows).drop(columns=["step 5 test", "logical and consistent with the EDA?"]).round(2).to_string())
