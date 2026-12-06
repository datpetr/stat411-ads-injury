"""Shared pieces of step 6: the features, a few helpers. No fitting on test data happens here."""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
DATA, TABLES, FIGS = ROOT / "data" / "processed", ROOT / "reports" / "tables", ROOT / "reports" / "figures" / "step6_features"
FIGS.mkdir(parents=True, exist_ok=True)
SEED = 411
MOVEMENT = {"stopped": "stopped/parked", "parked": "stopped/parked", "proceeding straight": "straight",
            "making left turn": "turning", "making right turn": "turning", "making u-turn": "turning",
            "changing lanes": "lane change/merge", "passing": "lane change/merge", "merging": "lane change/merge",
            "entering traffic": "lane change/merge", "backing": "backing/parking", "parking maneuver": "backing/parking"}
NOMINAL = ["partner_group", "road_group", "company_group", "weather_group", "movement_group"]
BINARY = ["ads_2plus", "cp_2plus", "night", "old_vehicle", "stopped", "operator_present"]
NUMERIC = ["vehicle_age", "log_speed", "hour_sin", "hour_cos"]
CANDIDATES = NOMINAL + BINARY + NUMERIC


def make_features(d):
    """Feature columns from the imputed raw columns (definitions in step_6_plan.md, step 2)."""
    f = d.copy()
    f["partner_group"] = f.crash_with
    f["road_group"] = f.roadway_type.where(f.roadway_type.isin(["street", "intersection", "parking lot"]), "other")
    f["ads_2plus"] = (f.n_sv_contact >= 2).astype(int)
    f["cp_2plus"] = (f.n_cp_contact >= 2).astype(int)
    f["night"] = f.hour.isin([21, 22, 23, 0, 1, 2]).astype(int)
    f["hour_sin"], f["hour_cos"] = np.sin(2 * np.pi * f.hour / 24), np.cos(2 * np.pi * f.hour / 24)
    f["vehicle_age"] = (f.inc_year - f.model_year).clip(lower=0)
    f["old_vehicle"] = (f.model_year <= 2023).astype(int)
    f["stopped"] = (f.speed_mph == 0).astype(int)
    f["log_speed"] = np.log1p(f.speed_mph)
    f["operator_present"] = (f.operator_present == "yes").astype(int)
    f["company_group"] = np.where(f.reporting_entity == "waymo llc", "Waymo", np.where(f.reporting_entity == "zoox, inc.", "Zoox", "other"))
    f["weather_group"] = np.where(f.weather == "clear", "clear", np.where(f.weather == "partly cloudy", "partly cloudy", "other"))
    f["movement_group"] = f.sv_movement.map(MOVEMENT).fillna("other")
    return f


def wilson(k, n, z=1.96):
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def cramers_v(a, b):
    t = pd.crosstab(a, b)
    if min(t.shape) < 2:
        return 0.0
    chi2 = stats.chi2_contingency(t, correction=False)[0]
    return float(np.sqrt(chi2 / (t.values.sum() * (min(t.shape) - 1))))


def eta(num, cat):
    g = [num[cat == c] for c in cat.unique()]
    grand = num.mean()
    ssb = sum(len(x) * (x.mean() - grand) ** 2 for x in g)
    return float(np.sqrt(ssb / ((num - grand) ** 2).sum()))


def assoc(d, a, b):
    """Strength 0-1 between two features: V (two categories), eta (number and category), |Spearman| (two numbers)."""
    na, nb = a in NUMERIC, b in NUMERIC
    if na and nb:
        return abs(stats.spearmanr(d[a], d[b]).statistic)
    if na or nb:
        n, c = (a, b) if na else (b, a)
        return eta(d[n], d[c])
    return cramers_v(d[a], d[b])


def strength_with_injury(d, f):
    """Link of one feature with injury: |point-biserial r| for numbers, Cramer's V for categories."""
    return abs(stats.pointbiserialr(d.y, d[f]).statistic) if f in NUMERIC else cramers_v(d[f], d.y)
