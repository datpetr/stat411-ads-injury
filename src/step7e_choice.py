"""Step 7.7: one comparison table of all fitted models and the final choice, fixed by a rule before the test set is opened.

Reads the tables of 7.2 (7b_cv_scores), 7.4 (7c_cv_scores) and 7.5 to 7.6 (7d_scores); nothing is refitted and the test set is not touched.
Rule (written before the choice): among the Full-set models of 7.4 in the imbalanced version (penalty and l1 ratio tuned on log-loss in inner folds,
best-value rule), take the one with the lowest cross-validated log-loss; balanced versions are not used because they did not raise AUC and
worsened the Brier score (7.6). Ties within 0.0005 log-loss go to the model that keeps all columns (Ridge), which is easiest to explain.
Tables 7e_comparison.csv, 7e_final_choice.csv.
"""
import pandas as pd

from step6_tools import TABLES

b = pd.read_csv(TABLES / "7b_cv_scores.csv")
c = pd.read_csv(TABLES / "7c_cv_scores.csv")
d = pd.read_csv(TABLES / "7d_scores.csv")
rows = []
for _, r in b.iterrows():
    rows.append({"step": "7.2", "input": r["set"], "model": "No penalty (plain, 5-set average)", "version": "Imbalanced", "AUC": r["AUC mean"], "AUC SD": r["AUC std"],
                 "log-loss": r["log-loss mean"], "Brier": r["Brier mean"], "calibration slope": r["calibration slope mean"]})
for _, r in c[c.rule != "one SE"].iterrows():
    rows.append({"step": "7.4", "input": r["input"], "model": r["model"], "version": "Imbalanced", "AUC": r["AUC mean"], "AUC SD": r["AUC std"],
                 "log-loss": r["log-loss mean"], "Brier": r["Brier mean"], "calibration slope": r["calibration slope mean"]})
for _, r in d.iterrows():
    rows.append({"step": "7.6", "input": "Full", "model": r["model"], "version": r["version"], "AUC": r["AUC mean"], "AUC SD": r["AUC std"], "log-loss": float("nan"),
                 "Brier": r["Brier mean"], "calibration slope": r["calibration slope mean"], "sensitivity (Youden)": r["sensitivity mean"],
                 "specificity (Youden)": r["specificity mean"], "balanced accuracy": r["balanced accuracy mean"], "kappa": r["kappa mean"], "F1": r["F1 mean"]})
comp = pd.DataFrame(rows)
comp.round(4).to_csv(TABLES / "7e_comparison.csv", index=False)

cand = comp[(comp.step == "7.4") & (comp.input == "Full") & (comp.model != "No penalty")].sort_values("log-loss")
best = cand["log-loss"].min()
tied = cand[cand["log-loss"] <= best + 0.0005]
pick = "Ridge" if "Ridge" in set(tied.model) else tied.iloc[0].model
row = cand[cand.model == pick].iloc[0]
pd.DataFrame([{"final model": f"{pick}, imbalanced, Full set (13 columns)", "cross-validated AUC": row["AUC"], "log-loss": row["log-loss"], "Brier": row["Brier"],
               "calibration slope": row["calibration slope"], "models within 0.0005 log-loss of the best": ", ".join(tied.model),
               "to fit in step 8": "on the whole training set: z-score all columns; penalty (and l1 ratio) by 5-fold CV on log-loss, best value; threshold = Youden's J on the 5-fold out-of-fold training probabilities",
               "test set use": "scored once in step 8"}]).round(4).to_csv(TABLES / "7e_final_choice.csv", index=False)
print(cand.round(4).to_string()); print(pd.read_csv(TABLES / "7e_final_choice.csv").T.to_string())
