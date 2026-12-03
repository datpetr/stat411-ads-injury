"""Step D, part 6: replication of the 12 main tests on the archive file (test plan, item 7.3)."""
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.stats.contingency_tables import StratifiedTable

from confirm_tests import main_tests, prepare

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
read = lambda s: pd.read_csv(ROOT / f"data/processed/sgo_ads_clean_{s}.csv", keep_default_na=False, na_values=[""])
cur, arc = main_tests(prepare(read("current"))), main_tests(prepare(read("archive")))

rows = []
for (_, c), (_, a) in zip(cur.iterrows(), arc.iterrows()):
    centre = 1.0 if c["measure"] == "odds ratio" else 0.0
    same_dir = c["measure"] == "Cramer's V" or np.sign(c["effect"] - centre) == np.sign(a["effect"] - centre)
    row = {"question": c["question"], "measure": c["measure"],
           "current": c["effect"], "current_low": c["effect_low"], "current_high": c["effect_high"],
           "current_p_holm": c["p_holm"], "archive_test": a["test"], "archive": a["effect"],
           "archive_low": a["effect_low"], "archive_high": a["effect_high"], "archive_p": a["p"],
           "archive_p_holm": a["p_holm"], "archive_n": a["n"], "archive_injuries": a["injuries"],
           "archive_large_sample_rule": a.get("large_sample_rule", np.nan), "same_direction": same_dir}
    if c["significant_holm"]:
        row["verdict"] = "replicated" if same_dir and a["significant_holm"] else "not replicated"
    else:
        row["verdict"] = ("archive finds an effect, same direction" if a["significant_holm"] and same_dir
                          else "archive finds the opposite effect" if a["significant_holm"]
                          else "no effect in either file")
    if c["measure"] == "odds ratio":  # do the odds ratios differ between the files?
        st = StratifiedTable([c["table"], a["table"]])
        row["breslow_day_p_files"] = st.test_equal_odds().pvalue
    rows.append(row)
rep = pd.DataFrame(rows)
rep.to_csv(TABLES / "12_replication.csv", index=False)
pd.set_option("display.width", 240)
print(f"archive: {int(prepare(read('archive'))['y'].sum())} injuries of {len(prepare(read('archive')))} records")
print(rep.drop(columns=["current_low", "current_high", "archive_low", "archive_high"]).round(4).to_string(index=False))
