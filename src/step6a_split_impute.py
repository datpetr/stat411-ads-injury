"""Step 6a: stratified 80/20 split and MICE without leakage.

The split uses the injury label (stratified, seed 411). The imputation models are fitted on the training records
only and without injury as a predictor; the test records are filled with those models.
5 imputed sets (training and test). Files data/processed/step6_{train,test}_imputed.csv, table 6a_split.csv.
"""
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[1]
OUT, TABLES = ROOT / "data" / "processed", ROOT / "reports" / "tables"
CATS = ["crash_with", "roadway_type", "sv_movement", "reporting_entity", "weather", "operator_present"]
NUMS = ["speed_mph", "model_year", "hour", "n_sv_contact", "n_cp_contact"]
VARS = CATS + NUMS
M, ITERS, DONORS, SEED = 5, 10, 5, 411


def design(cur, target):
    parts = []
    for c in VARS:
        if c == target:
            continue
        if c in NUMS:
            v = cur[c].astype(float)
            parts.append(((v - v.mean()) / v.std()).to_frame(c))
        else:
            parts.append(pd.get_dummies(cur[c], prefix=c, drop_first=True, dtype=float))
    if target != "hour":
        parts.append(pd.DataFrame({"hour_sin": np.sin(2 * np.pi * cur["hour"] / 24),
                                   "hour_cos": np.cos(2 * np.pi * cur["hour"] / 24)}, index=cur.index))
    return pd.concat(parts, axis=1).to_numpy(dtype=float)


def draw(X, y, miss, train, is_cat, rng):
    """Fit on a bootstrap of the known TRAINING rows; fill every missing row (training and test)."""
    fit, mis = np.flatnonzero(~miss & train), np.flatnonzero(miss)
    boot = rng.choice(fit, len(fit))
    if is_cat:
        if len(np.unique(y[boot])) < 2:
            return y[rng.choice(fit, len(mis))]
        model = LogisticRegression(max_iter=1000).fit(X[boot], y[boot])
        p = model.predict_proba(X[mis])
        idx = (p.cumsum(axis=1) < rng.random(len(mis))[:, None]).sum(axis=1).clip(max=p.shape[1] - 1)
        return model.classes_[idx]
    full, star = Ridge(alpha=1e-3).fit(X[fit], y[fit]), Ridge(alpha=1e-3).fit(X[boot], y[boot])
    near = np.argsort(np.abs(full.predict(X[fit])[None, :] - star.predict(X[mis])[:, None]), axis=1)[:, :DONORS]
    return y[fit][near[np.arange(len(mis)), rng.integers(0, DONORS, len(mis))]]


def mice(d, train, seed):
    rng = np.random.default_rng(seed)
    miss = d[VARS].isna()
    cur = d[VARS].copy()
    for c in VARS:  # start: random known training values
        m = miss[c].to_numpy()
        cur.loc[m, c] = rng.choice(d.loc[~m & train, c].to_numpy(), m.sum())
    for _ in range(ITERS):
        for c in VARS:
            m = miss[c].to_numpy()
            if not m.any():
                continue
            vals = draw(design(cur, c), cur[c].to_numpy() if c in CATS else cur[c].to_numpy().astype(float), m, train, c in CATS, rng)
            cur.loc[m, c] = vals
            rule = (cur["crash_with"] == "fixed object/animal") & miss["n_cp_contact"]  # fixed objects: no partner contact areas
            cur.loc[rule, "n_cp_contact"] = 0
    return cur


if __name__ == "__main__":
    d = pd.read_csv(OUT / "sgo_ads_gaps_current.csv", keep_default_na=False, na_values=[""])
    d = d[d.injury.notna()].reset_index(drop=True)
    d["y"] = (d.injury == "yes").astype(int)
    idx_tr, idx_te = train_test_split(d.index, test_size=0.2, stratify=d.y, random_state=SEED)
    d["split"] = "train"
    d.loc[idx_te, "split"] = "test"
    train = (d.split == "train").to_numpy()
    sets, t0 = [], time.time()
    for i in range(1, M + 1):
        cur = mice(d, train, SEED + i)
        sets.append(d[["report_id", "inc_year", "y", "split"]].join(cur).assign(imp=i))
    out = pd.concat(sets)
    out[out.split == "train"].to_csv(OUT / "step6_train_imputed.csv", index=False)
    out[out.split == "test"].to_csv(OUT / "step6_test_imputed.csv", index=False)
    gaps = d[VARS].isna().groupby(d.split).sum().T
    summary = pd.DataFrame({"split": ["train", "test"], "records": [train.sum(), (~train).sum()],
                            "injured": [d.y[train].sum(), d.y[~train].sum()],
                            "injury share %": [100 * d.y[train].mean(), 100 * d.y[~train].mean()],
                            "empty predictor cells": [int(gaps["train"].sum()), int(gaps["test"].sum())]})
    summary.to_csv(TABLES / "6a_split.csv", index=False)
    print(summary.to_string(index=False)); print(f"{M} sets in {time.time() - t0:.0f} s")
    left = out[VARS].isna().sum().sum()
    print("empty cells left in the imputed files:", left)
