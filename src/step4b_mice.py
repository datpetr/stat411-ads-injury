"""Step 4b: multiple imputation by chained equations (MICE), with a delta shift for the MNAR sensitivity analysis.

Categories: logistic (multinomial) model, value drawn from the predicted probabilities.
Numbers and counts: predictive mean matching (PMM, 5 donors).
Each model is refitted on a bootstrap sample of the known rows (parameter uncertainty).
Rule first: a fixed object or animal has no contact areas (partner contact areas = 0).
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression, Ridge

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed"
CATS = ["crash_with", "roadway_type", "sv_movement", "reporting_entity", "weather", "operator_present", "injury"]
NUMS = ["speed_mph", "model_year", "hour", "n_sv_contact", "n_cp_contact"]
VARS = CATS + NUMS
M, ITERS, DONORS, SEED = 20, 10, 5, 411


def design(cur: pd.DataFrame, target: str) -> np.ndarray:
    """Predictors for one target: all other variables; categories as 0/1 columns, numbers standardised."""
    parts = []
    for c in VARS:
        if c == target:
            continue
        if c in NUMS:
            v = cur[c].astype(float)
            parts.append(((v - v.mean()) / v.std()).to_frame(c))
        else:
            parts.append(pd.get_dummies(cur[c], prefix=c, drop_first=True, dtype=float))
    if target != "hour":  # hour is circular: also give its sine and cosine
        parts.append(pd.DataFrame({"hour_sin": np.sin(2 * np.pi * cur["hour"] / 24),
                                   "hour_cos": np.cos(2 * np.pi * cur["hour"] / 24)}, index=cur.index))
    return pd.concat(parts, axis=1).to_numpy(dtype=float)


def draw_category(X, y, miss, rng):
    """Fit on a bootstrap of the known rows, draw each missing value from its predicted probabilities."""
    obs, mis = np.flatnonzero(~miss), np.flatnonzero(miss)
    boot = rng.choice(obs, len(obs))
    if len(np.unique(y[boot])) < 2:
        return y[rng.choice(obs, len(mis))], None
    model = LogisticRegression(max_iter=1000).fit(X[boot], y[boot])
    p = model.predict_proba(X[mis])
    u = rng.random(len(mis))[:, None]
    idx = (p.cumsum(axis=1) < u).sum(axis=1).clip(max=p.shape[1] - 1)
    return model.classes_[idx], p


def draw_pmm(X, y, miss, rng):
    """Predictive mean matching: predicted value of a missing row (bootstrap fit) -> one of the 5 closest donors."""
    obs, mis = np.flatnonzero(~miss), np.flatnonzero(miss)
    boot = rng.choice(obs, len(obs))
    full = Ridge(alpha=1e-3).fit(X[obs], y[obs])
    star = Ridge(alpha=1e-3).fit(X[boot], y[boot])
    pred_obs, pred_mis = full.predict(X[obs]), star.predict(X[mis])
    near = np.argsort(np.abs(pred_obs[None, :] - pred_mis[:, None]), axis=1)[:, :DONORS]
    pick = near[np.arange(len(mis)), rng.integers(0, DONORS, len(mis))]
    return y[obs][pick]


def mice(d: pd.DataFrame, seed: int, delta_cp: float = 0.0, trace: list | None = None, imp: int = 0):
    """One imputed data set. delta_cp shifts imputed partner contact areas (MNAR scenario), kept in 0-3."""
    rng = np.random.default_rng(seed)
    miss = d[VARS].isna()
    cur = d[VARS].copy()
    for c in VARS:  # start: random known values
        m = miss[c].to_numpy()
        cur.loc[m, c] = rng.choice(d.loc[~m, c].to_numpy(), m.sum())
    p_injury = None
    for it in range(ITERS):
        for c in VARS:
            m = miss[c].to_numpy()
            if not m.any():
                continue
            X = design(cur, c)
            y = cur[c].to_numpy()
            if c in CATS:
                vals, p = draw_category(X, y, m, rng)
                if c == "injury" and p is not None:
                    p_injury = p[:, list(np.unique(y[~m])).index("yes")]
            else:
                vals = draw_pmm(X, y.astype(float), m, rng)
                if c == "n_cp_contact":
                    vals = np.clip(np.round(vals + delta_cp), 0, 3)
            cur.loc[m, c] = vals
            if c == "n_cp_contact" or c == "crash_with":  # rule: fixed objects have no contact areas
                rule = (cur["crash_with"] == "fixed object/animal") & miss["n_cp_contact"]
                cur.loc[rule, "n_cp_contact"] = 0
            if trace is not None:
                v = cur.loc[m, c]
                stat = v.astype(float).mean() if c in NUMS else (v == d[c].mode()[0]).mean()
                trace.append({"imp": imp, "iteration": it + 1, "variable": c, "statistic": stat})
    out = d[["report_id", "inc_year"]].join(cur)
    out["injury_imputed"] = miss["injury"].to_numpy()
    out["p_injury"] = np.nan
    if p_injury is not None:
        out.loc[miss["injury"].to_numpy(), "p_injury"] = p_injury
    return out


if __name__ == "__main__":
    d = pd.read_csv(OUT / "sgo_ads_gaps_current.csv", keep_default_na=False, na_values=[""])
    scenarios = {"mar": 0.0, "cp_minus1": -1.0, "cp_plus1": 1.0}
    chosen = sys.argv[1:] or list(scenarios)
    for name in chosen:
        t0, trace, sets = time.time(), [], []
        for i in range(1, M + 1):
            sets.append(mice(d, SEED + i, scenarios[name], trace if name == "mar" else None, i).assign(imp=i))
        pd.concat(sets).to_csv(OUT / f"mice_{name}_current.csv", index=False)
        if name == "mar":
            pd.DataFrame(trace).to_csv(ROOT / "reports" / "tables" / "4b_mice_trace.csv", index=False)
        print(f"{name}: {M} imputations x {ITERS} iterations in {time.time() - t0:.0f} s")
