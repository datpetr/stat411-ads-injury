"""Step 8.1: logistic models on PCA and FAMD components, scored in the 15 outer folds of 7.1 (training data only, no test set).

Inputs: the Full features (13 columns). Reducers are refitted in every outer training part; the number of components comes from
parallel analysis in that part. Models: plain logistic and Ridge (penalty by 5 inner folds, log-loss) on the components.
Baselines in the same folds: plain logistic on Full and on All candidates. Folds and imputed sets as in step 7; scores averaged over the 5 sets.
Tables 8a_*.csv.
"""
import warnings

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.preprocessing import StandardScaler

from feature_tools import parallel_analysis
from step6_tools import SEED, TABLES
from step7_tools import FULL, SETS, cal_slope, corrected_t, holm, inner_folds, load, make_design, outer_folds

warnings.filterwarnings("ignore")
CAT = [f for f in FULL if f != "vehicle_age"]
NUM = ["vehicle_age"]
CS = np.logspace(-2.5, 1, 8)


class FAMD:
    """Numbers z-scored, each category level as 0/1 centred and divided by sqrt(share), then PCA; k by parallel analysis."""

    def fit(self, d):
        self.mu, self.sd = d[NUM].mean().to_numpy(), d[NUM].std(ddof=0).to_numpy()
        self.levels = [(c, lv) for c in CAT for lv in sorted(d[c].unique())]
        self.share = np.array([(d[c] == lv).mean() for c, lv in self.levels])
        m = self.matrix(d)
        eig = np.sort(np.linalg.eigvalsh(np.cov(m, rowvar=False)))[::-1]
        rng = np.random.default_rng(SEED)
        null = np.array([np.sort(np.linalg.eigvalsh(np.cov(np.column_stack([rng.permutation(c) for c in m.T]), rowvar=False)))[::-1] for _ in range(100)])
        above = eig > np.percentile(null, 95, axis=0)
        self.k = max(1, int(np.argmin(above)) if not above.all() else len(eig))
        self.pca = PCA().fit(m)
        return self

    def matrix(self, d):
        num = (d[NUM].to_numpy(float) - self.mu) / self.sd
        ind = np.column_stack([(d[c] == lv).to_numpy(float) for c, lv in self.levels])
        return np.column_stack([num, (ind - self.share) / np.sqrt(self.share)])

    def transform(self, d):
        return self.pca.transform(self.matrix(d))[:, :self.k]


def ridge_fit(xa, ya):
    """Ridge logistic with C chosen by 5 inner folds on log-loss."""
    loss = np.zeros(len(CS))
    for tr, va in inner_folds(ya):
        for j, c in enumerate(CS):
            loss[j] += log_loss(ya[va], LogisticRegression(C=c, max_iter=3000).fit(xa[tr], ya[tr]).predict_proba(xa[va])[:, 1])
    return LogisticRegression(C=CS[int(np.argmin(loss))], max_iter=3000).fit(xa, ya)


def one(m, i, a, b, d, y):
    """All models for one imputed set and one outer fold."""
    da, db = d.iloc[a].reset_index(drop=True), d.iloc[b].reset_index(drop=True)
    ya, yb = y[a], y[b]
    out = []

    def add(name, pr, cols):
        out.append({"model": name, "imputed set": m, "fold": i, "AUC": roc_auc_score(yb, pr), "log-loss": log_loss(yb, pr), "Brier": brier_score_loss(yb, pr),
                    "calibration slope": cal_slope(yb, pr), "columns": cols})

    for nm in ["All candidates", "Full"]:
        xa, xb = make_design(da, db, SETS[nm])
        add(f"Logistic, {nm}", LogisticRegression(penalty=None, max_iter=3000).fit(xa, ya).predict_proba(xb)[:, 1], xa.shape[1])
    xa, xb = make_design(da, db, FULL)
    sc = StandardScaler().fit(xa)
    za, zb = sc.transform(xa), sc.transform(xb)
    pca = PCA().fit(za)
    k, _, _ = parallel_analysis(za, np.random.default_rng(SEED), reps=100)
    k = max(k, 1)
    famd = FAMD().fit(da)
    for nm, (ca, cb) in {"PCA": (pca.transform(za)[:, :k], pca.transform(zb)[:, :k]), "FAMD": (famd.transform(da), famd.transform(db))}.items():
        add(f"Logistic, {nm}", LogisticRegression(penalty=None, max_iter=3000).fit(ca, ya).predict_proba(cb)[:, 1], ca.shape[1])
        add(f"Ridge, {nm}", ridge_fit(ca, ya).predict_proba(cb)[:, 1], ca.shape[1])
    return out


if __name__ == "__main__":
    sets5 = load("train")
    y = sets5[1].y.to_numpy()
    folds = outer_folds(y)
    res = Parallel(n_jobs=-1)(delayed(one)(m, i, a, b, d, y) for m, d in sets5.items() for i, (a, b) in enumerate(folds))
    sc = pd.DataFrame([r for rr in res for r in rr])
    perfold = sc.groupby(["model", "fold"])[["AUC", "log-loss", "Brier", "calibration slope", "columns"]].mean().reset_index()
    summ = perfold.groupby("model")[["AUC", "log-loss", "Brier", "calibration slope", "columns"]].agg(["mean", "std"])
    summ.columns = [f"{a} {b}" for a, b in summ.columns]
    summ = summ.drop(columns="columns std").rename(columns={"columns mean": "columns (mean)"})
    summ.round(4).to_csv(TABLES / "8a_cv_reduction.csv")
    # each model against plain logistic on Full, same folds, corrected t-test (Holm)
    base = "Logistic, Full"
    tt = []
    for metric in ["AUC", "log-loss"]:
        w = perfold.pivot(index="fold", columns="model", values=metric)
        for nm in w.columns.drop(base):
            diff = (w[nm] - w[base]).to_numpy()
            t, p = corrected_t(diff, 1098, 274)
            tt.append({"metric": metric, "model": nm, "mean difference from Full": diff.mean(), "corrected t": t, "p": p})
    tt = pd.DataFrame(tt)
    tt["Holm p"] = tt.groupby("metric").p.transform(lambda s: holm(s.to_numpy()))
    tt.round(4).to_csv(TABLES / "8a_cv_tests.csv", index=False)
    print(summ.round(3).to_string())
    print(tt.round(3).to_string())
