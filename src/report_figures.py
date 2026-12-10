"""Report figures: a) link of each variable with injury (what was dropped), b) main trends, MICE sensitivity.

Design rules: one colour meaning in all panels (orange = more injuries, blue = fewer, grey = unclear);
colour only what matters in context; labels written on the figure instead of legends; plain-language hints on the axes.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter, NullFormatter

ROOT = Path(__file__).resolve().parents[1]
TABLES, OUT = ROOT / "reports" / "tables", ROOT / "report" / "figures"
plt.rcParams.update({"font.size": 8.5, "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "axes.labelsize": 9,
                     "axes.titlesize": 9.5, "font.family": "serif", "axes.spines.top": False, "axes.spines.right": False})
BLUE, ORANGE, GREY, DARK, PURPLE, BAR = "#1f77b4", "#ff7f0e", "#8c8c8c", "#444444", "#7b3294", "#b4bcc6"
plain = FuncFormatter(lambda x, _: f"{x:g}")


def log_axis(ax, lo, hi, ticks):
    ax.set_xscale("log")
    ax.set_xlim(lo, hi)
    ax.set_xticks(ticks)
    ax.xaxis.set_major_formatter(plain)
    ax.xaxis.set_minor_formatter(NullFormatter())


# ---------------------------------------------------------------- Figure 1: what we keep, what the trends are
assoc = pd.read_csv(TABLES / "c2_association_matrix.csv", index_col=0)["injury"].drop("injury").sort_values()
names = {"crash_with": "Crash partner", "roadway_type": "Road type", "sv_movement": "Movement", "reporting_entity": "Company",
         "operator_present": "Operator present", "within_odd": "Within ODD", "weather": "Weather",
         "n_sv_contact": "ADS contact areas", "n_cp_contact": "Partner contact areas", "speed_mph": "Speed",
         "hour": "Hour", "inc_month": "Month", "model_year": "Model year"}
dropped = {"within_odd", "inc_month"}

fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 3.7), gridspec_kw={"width_ratios": [0.8, 1.4], "wspace": 1.05})
a.barh([names[i] for i in assoc.index], assoc.values, color=[PURPLE if i in dropped else BAR for i in assoc.index], height=0.7)
for y, (i, v) in enumerate(assoc.items()):
    a.text(v + 0.005, y, f"{v:.2f}", va="center", fontsize=8, color=PURPLE if i in dropped else "black")
    if i in dropped:
        a.text(0.09, y, "dropped: no link", va="center", fontsize=8, color=PURPLE, fontweight="bold")
a.set_xlim(0, 0.3)
a.set_xticks([0, 0.1, 0.2])
a.set_xlabel("strength of link with injury\n(0 = none; Cramér's V, or |r| for numbers)")
a.set_title("a) Which variables matter", loc="left")

o = pd.read_csv(TABLES / "c2_odds_ratios.csv")
rates = pd.read_csv(TABLES / "c2_rates.csv")


def rate(v, lv):
    r = rates[(rates.variable == v) & (rates.level.astype(str).str.replace(r"\.0$", "", regex=True) == lv)].iloc[0]
    return r.rate * 100, int(r.records)


def effect(v, lv):
    return o[(o.variable == v) & (o.level.astype(str).str.replace(r"\.0$", "", regex=True) == lv)].iloc[0]


groups = [("Crash partner (against light vehicles: %s)", ("crash_with", "light vehicle"),
           [("Vulnerable road user", "crash_with", "vulnerable road user"), ("Fixed object / animal", "crash_with", "fixed object/animal"),
            ("Heavy vehicle", "crash_with", "heavy vehicle"), ("Other / unknown", "crash_with", "other/unknown")]),
          ("Road (against street: %s)", ("roadway_type", "street"), [("Parking lot", "roadway_type", "parking lot")]),
          ("ADS contact areas (against 1 area: %s)", ("n_sv_contact", "1"), [("2 areas", "n_sv_contact", "2")]),
          ("Partner contact areas (against 1 area: %s)", ("n_cp_contact", "1"),
           [("2 areas", "n_cp_contact", "2"), ("0 areas", "n_cp_contact", "0")]),
          ("Operator (against none: %s)", ("operator_present", "no"), [("Operator present", "operator_present", "yes")])]
y, ticks, labels = 0, [], []
b.text(1.04, 1.0, "injured", transform=b.transAxes, fontsize=8.5, fontweight="bold", va="bottom")
b.text(1.34, 1.0, "odds ratio (95% CI)", transform=b.transAxes, fontsize=8.5, fontweight="bold", va="bottom")
for head, ref, rows in groups:  # group header inside the plot, on its own line
    b.text(0.01, y, head % f"{rate(*ref)[0]:.0f}% injured", transform=b.get_yaxis_transform(), ha="left", va="center",
           fontsize=8, fontweight="bold", color=DARK, bbox=dict(fc="white", ec="none", pad=1.5))
    y += 1
    for lab, v, lv in rows:
        e, (pct, n) = effect(v, lv), rate(v, lv)
        c = GREY if e.ci_low <= 1 <= e.ci_high else (ORANGE if e.odds_ratio > 1 else BLUE)
        b.plot([e.ci_low, e.ci_high], [y, y], color=c, lw=2.2, solid_capstyle="butt")
        b.plot(e.odds_ratio, y, "o", color=c, ms=5.5)
        b.text(-0.03, y, lab, transform=b.get_yaxis_transform(), ha="right", va="center", fontsize=8.5)
        b.text(1.04, y, f"{pct:.0f}%", transform=b.get_yaxis_transform(), va="center", fontsize=8.5)
        b.text(1.34, y, f"{e.odds_ratio:.2f} ({e.ci_low:.2f}-{e.ci_high:.2f})", transform=b.get_yaxis_transform(), va="center",
               fontsize=8.5, color=c if c != GREY else "black")
        y += 1
    y += 0.4
b.set_ylim(y - 0.6, -0.8)
b.axvline(1, color="black", lw=0.8)
log_axis(b, 0.005, 15, [0.01, 0.1, 1, 10])
b.set_yticks([])
b.spines["left"].set_visible(False)
b.set_xlabel("odds ratio of injury (log scale)\n$\\leftarrow$ fewer injuries     more injuries $\\rightarrow$")
b.set_title("b) Main trends", loc="left")
# each panel is saved on its own, so that both fit into one column of the report
for shown, hidden, name in ((a, b, "r_eda_strength.pdf"), (b, a, "r_eda_trends.pdf")):
    hidden.set_visible(False)
    shown.set_visible(True)
    if shown is b:
        b.set_position([0.3, 0.12, 0.31, 0.8])
        fig.set_size_inches(7.2, 4.1)
    fig.savefig(OUT / name, bbox_inches="tight")
plt.close(fig)

# ---------------------------------------------------------------- Figure 2: MICE sensitivity
s = pd.read_csv(TABLES / "4d_sensitivity.csv")
terms = ["Vulnerable road user", "Partner contact 2+", "ADS contact 2+", "Parking lot", "Night (21-2 h)",
         "Model year 2023 or older", "Operator present"]
lab = {"Partner contact 2+": "2+ partner contact areas", "ADS contact 2+": "2+ ADS contact areas",
       "Night (21-2 h)": "Night (21 to 2 h)", "Model year 2023 or older": "Model year 2023 or older"}
fig, ax = plt.subplots(figsize=(7.2, 2.9))
ax.text(1.03, 1.0, "MAR (range over MNAR)", transform=ax.transAxes, fontsize=8.5, fontweight="bold", va="bottom")
ax.text(1.36, 1.0, "significant (p < 0.05)", transform=ax.transAxes, fontsize=8.5, fontweight="bold", va="bottom")
for i, t in enumerate(terms):
    d = s[s.term == t]
    mar = d[d.scenario == "MAR (imputed injuries left out)"].iloc[0]
    cc = d[d.scenario == "complete cases (no imputation)"].iloc[0]
    mn = d[d.scenario.str.startswith(("partner contact:", "unknown injury:"))]
    allsc = d[d.scenario != "complete cases (no imputation)"]
    ax.plot([mn.OR.min(), mn.OR.max()], [i, i], color=DARK, lw=9, alpha=0.35, solid_capstyle="butt")
    ax.errorbar(mar.OR, i, xerr=[[mar.OR - mar.lo], [mar.hi - mar.OR]], fmt="o", color=BLUE, ms=6, lw=1.6, capsize=3)
    if cc.OR > 0.01:  # parking lot: no injury among complete records, odds ratio not estimable
        ax.plot(cc.OR, i, "D", mfc="white", mec=GREY, ms=6, mew=1.4)
    k = int((allsc.p < 0.05).sum())
    f = "{:.2f}" if mar.OR < 1 else "{:.1f}"
    ax.text(1.03, i, f"{f.format(mar.OR)}  ({f.format(mn.OR.min())} to {f.format(mn.OR.max())})",
            transform=ax.get_yaxis_transform(), va="center", fontsize=8.5)
    ax.text(1.36, i, "in all 12 scenarios" if k == 12 else ("in none of 12" if k == 0 else f"in {k} of 12"),
            transform=ax.get_yaxis_transform(), va="center", fontsize=8.5, fontweight="bold" if k in (0, 12) else "normal")
ax.axvline(1, color="black", lw=0.8, ls="--")
log_axis(ax, 0.008, 25, [0.01, 0.1, 1, 10])
ax.set_yticks(range(len(terms)), [lab.get(t, t) for t in terms])
ax.set_ylim(len(terms) - 0.5, -0.6)
ax.set_xlabel("odds ratio of injury (log scale)\n$\\leftarrow$ fewer injuries     more injuries $\\rightarrow$")
ax.legend(handles=[plt.Line2D([], [], marker="o", color=BLUE, lw=1.6, ms=6), plt.Line2D([], [], color=DARK, lw=9, alpha=0.35),
                   plt.Line2D([], [], marker="D", mfc="white", mec=GREY, ls="", ms=6, mew=1.4)],
          labels=["MAR (our choice), 95% interval", "range of the 10 MNAR scenarios", "complete records only"],
          loc="upper center", bbox_to_anchor=(0.4, -0.32), ncol=3, fontsize=8, frameon=False)
fig.savefig(OUT / "r_mice_sensitivity.pdf", bbox_inches="tight")
plt.close(fig)
print("ok")
