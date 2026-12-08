"""Step 5d: forest plot of the odds ratios, current file against the archive file (replication).

Figure reports/figures/step5_tests/5d_replication.png (and report/figures/r_replication.pdf).
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
T = ROOT / "reports" / "tables"
plt.rcParams.update({"xtick.labelsize": 9, "ytick.labelsize": 9, "axes.labelsize": 10, "axes.titlesize": 11, "font.size": 9})
cur = pd.read_csv(T / "5b_count_tests.csv").set_index("test")
arc = pd.read_csv(T / "5c_archive.csv").set_index("test")

ROWS = [("Vulnerable road user vs light vehicle", "Q1 follow-up: vulnerable road user vs light vehicle"),
        ("Heavy vehicle vs light vehicle", "Q1 follow-up: heavy vehicle vs light vehicle"),
        ("Fixed object vs light vehicle", "Q1 follow-up: fixed object/animal vs light vehicle"),
        ("Other/unknown vs light vehicle", "Q1 follow-up: other/unknown vs light vehicle"),
        ("ADS contact areas 2+", "Q2a: ADS contact 2+ vs 0-1"),
        ("Partner contact areas 2+", "Q2b: partner contact 2+ vs 0-1"),
        ("Parking lot vs other roads", "Q3b: parking lot vs other roads"),
        ("Night (21-2 h) vs day", "Q3c: night (21-2 h) vs day")]
GREY, DARK = "#9a9a9a", "#2b2b2b"
fig, ax = plt.subplots(figsize=(7.2, 4.2))
for i, (lab, key) in enumerate(ROWS):
    y = len(ROWS) - i
    c, a = cur.loc[key], arc.loc[key]
    ax.plot([c["OR low"], c["OR high"]], [y + 0.14] * 2, color=DARK, lw=1.8)
    ax.plot(c["OR"], y + 0.14, "o", color=DARK, ms=6)
    ax.plot([a["archive OR low"], a["archive OR high"]], [y - 0.14] * 2, color=GREY, lw=1.8)
    ax.plot(a["archive OR"], y - 0.14, "o", mfc="white", mec=GREY, mew=1.8, ms=6)
    side = "more" if c["OR"] > 1 else "fewer"
    if bool(a["replicates"]):
        note, col = f"Yes: {side} injuries there too", DARK
    elif (c["OR"] > 1) == (a["archive OR"] > 1):
        note, col = f"Unsure: {side} injuries there too,\nbut may be chance (p = {a['Holm p (archive)']:.2f})", "#555555"
    else:
        note, col = f"No: not {side} injuries there", "#b05500"
    ax.text(1.02, (y - 0.5) / len(ROWS), note, transform=ax.transAxes, va="center", ha="left", fontsize=8.5, color=col, clip_on=False)
ax.text(1.02, 1.01, "Seen in the older reports too?", transform=ax.transAxes, ha="left", va="bottom", fontsize=9,
        fontweight="bold", clip_on=False)
ax.axvline(1, color="k", lw=0.8)
ax.set_xscale("log"); ax.set_xlim(0.005, 100)
ax.set_xticks([0.01, 0.1, 1, 10]); ax.set_xticklabels(["0.01", "0.1", "1", "10"])
ax.set_yticks(range(len(ROWS), 0, -1)); ax.set_yticklabels([r[0] for r in ROWS])
ax.set_xlabel("odds ratio of injury (95% interval)\n<- fewer injuries | more injuries ->")
ax.plot([], [], "o", color=DARK, label="our finding (current reports)")
ax.plot([], [], "o", mfc="white", mec=GREY, mew=1.8, label="check on older reports (2021-2025)")
ax.legend(loc="upper center", bbox_to_anchor=(0.4, -0.22), ncol=2, frameon=False, fontsize=8.5)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
ax.set_xlim(0.005, 40)
fig.tight_layout(rect=(0, 0, 0.84, 1))
fig.savefig(ROOT / "reports" / "figures" / "step5_tests" / "5d_replication.png", dpi=170)
fig.savefig(ROOT / "report" / "figures" / "r_replication.pdf")
