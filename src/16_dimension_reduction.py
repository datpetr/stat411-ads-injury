"""Step E, part 3: PCA, t-SNE and UMAP on the training design, with tuning and a stability check."""
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import umap
from scipy.spatial import procrustes
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE, trustworthiness
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from feature_tools import design, parallel_analysis, references

warnings.filterwarnings("ignore", message=".*n_jobs value.*")  # UMAP note about seeds and threads
ROOT = Path(__file__).resolve().parents[1]
TABLES, FIG = ROOT / "reports" / "tables", ROOT / "reports" / "figures"
SEED, K_TRUST = 411, 10

d = pd.read_csv(ROOT / "data/processed/sgo_ads_features.csv")
tr = d[d["split"] == "train"].reset_index(drop=True)
cand = pd.read_csv(TABLES / "14_candidates.csv")["feature"].tolist()
x = design(tr, cand, references(tr))
z = StandardScaler().fit_transform(x)  # all inputs on the same scale (PCA on the correlation matrix)
y = tr["y"].to_numpy()
partner = tr["crash_with"].to_numpy()
pd.DataFrame([{"records": len(x), "distinct_profiles": len(x.drop_duplicates()), "columns": x.shape[1]}]).to_csv(
    TABLES / "16_facts.csv", index=False)  # many identical records: why the maps show tight groups

# PCA
pca = PCA().fit(z)
k_pa, eig, cut = parallel_analysis(z, np.random.default_rng(SEED), reps=200)
cum = np.cumsum(pca.explained_variance_ratio_)
rules = pd.DataFrame([{"rule": "80% of variance", "components": int(np.argmax(cum >= 0.8)) + 1},
                      {"rule": "Kaiser (eigenvalue > 1)", "components": int((eig > 1).sum())},
                      {"rule": "parallel analysis (95th percentile)", "components": k_pa}])
rules.to_csv(TABLES / "16_pca_rules.csv", index=False)
pd.DataFrame({"component": np.arange(1, len(eig) + 1), "eigenvalue": eig, "parallel_95": cut,
              "share": pca.explained_variance_ratio_, "cumulative": cum}).to_csv(TABLES / "16_pca_variance.csv",
                                                                                 index=False)
load = pd.DataFrame(pca.components_[:k_pa].T * np.sqrt(eig[:k_pa]), index=x.columns,
                    columns=[f"PC{i + 1}" for i in range(k_pa)])  # loadings = correlations with the inputs
load.round(3).to_csv(TABLES / "16_pca_loadings.csv")
print(rules.to_string())
print(load.iloc[:, :4].round(2).to_string())
pcs = pca.transform(z)


def quality(emb):
    """Trustworthiness (neighbours kept), silhouette by injury and by crash partner."""
    return {"trustworthiness": trustworthiness(z, emb, n_neighbors=K_TRUST),
            "silhouette_injury": silhouette_score(emb, y), "silhouette_partner": silhouette_score(emb, partner)}


def make_umap(nn, md, seed):
    """UMAP with the 0.5 layout and a PCA start (the spectral start fails: the neighbour graph is split)."""
    return umap.UMAP(n_neighbors=nn, min_dist=md, random_state=seed, init="pca", compatibility_layout=True)


rows = [{"method": "PCA", "setting": "PC1, PC2", **quality(pcs[:, :2])}]
emb = {}
for perp in [5, 15, 30, 50]:
    e = TSNE(perplexity=perp, init="pca", random_state=SEED, max_iter=1000).fit_transform(z)
    emb[("t-SNE", f"perplexity {perp}")] = e
    rows.append({"method": "t-SNE", "setting": f"perplexity {perp}", **quality(e)})
for nn in [5, 15, 50]:
    for md in [0.0, 0.1, 0.5]:
        e = make_umap(nn, md, SEED).fit_transform(z)
        emb[("UMAP", f"n_neighbors {nn}, min_dist {md}")] = e
        rows.append({"method": "UMAP", "setting": f"n_neighbors {nn}, min_dist {md}", **quality(e)})
grid = pd.DataFrame(rows)
grid.to_csv(TABLES / "16_tuning.csv", index=False)
print(grid.round(3).to_string())
best = grid[grid["method"] != "PCA"].loc[lambda g: g.groupby("method")["trustworthiness"].idxmax()]


# Stability: the best setting with three seeds; Procrustes disparity against the first (0 = same shape)
def run(method, setting, seed):
    if method == "t-SNE":  # PCA start gives the same map for any seed, so random starts are compared
        return TSNE(perplexity=int(setting.split()[-1]), init="random", random_state=seed,
                    max_iter=1000).fit_transform(z)
    nn, md = setting.replace("n_neighbors ", "").replace("min_dist ", "").split(", ")
    return make_umap(int(nn), float(md), seed).fit_transform(z)


stab = []
for _, r in best.iterrows():
    first = emb[(r["method"], r["setting"])]
    for s in [SEED + 1, SEED + 2]:
        e = run(r["method"], r["setting"], s)
        stab.append({"method": r["method"], "setting": r["setting"], "seed": s, **quality(e),
                     "procrustes_vs_seed_411": procrustes(first, e)[2]})
stab = pd.DataFrame(stab)
stab.to_csv(TABLES / "16_stability.csv", index=False)
print(stab.round(3).to_string())

# Figures
plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False})
COL = {0: "#c9c9c9", 1: "#c0392b"}
PCOL = dict(zip(sorted(set(partner)), ["#4c72b0", "#dd8452", "#55a868", "#8172b3", "#c44e52"]))


def scatter(ax, e, by):
    if by == "injury":
        # identical records sit on one spot: no injury large and opaque, injury small and see-through on top
        ax.scatter(*e[y == 0].T, s=8, c=COL[0], label="no injury", lw=0)
        ax.scatter(*e[y == 1].T, s=2, c=COL[1], label="injury", lw=0, alpha=0.6)
    else:
        for lv, c in PCOL.items():
            ax.scatter(*e[partner == lv].T, s=3, c=c, label=lv, lw=0)
    ax.set_xticks([])
    ax.set_yticks([])


fig, ax = plt.subplots(1, 2, figsize=(7, 2.6))
n = np.arange(1, len(eig) + 1)
ax[0].plot(n, eig, "o-", ms=3, label="data")
ax[0].plot(n, cut, "--", color="grey", label="parallel analysis, 95%")
ax[0].axhline(1, color="grey", lw=0.5)
ax[0].set(xlabel="component", ylabel="eigenvalue")
ax[0].legend(frameon=False)
ax[1].plot(n, cum, "o-", ms=3)
ax[1].axhline(0.8, color="grey", lw=0.5)
ax[1].set(xlabel="component", ylabel="cumulative share of variance")
fig.tight_layout()
fig.savefig(FIG / "16_pca_scree.pdf")
fig.savefig(FIG / "16_pca_scree.png", dpi=200)

for method, shape in [("t-SNE", (1, 4)), ("UMAP", (3, 3))]:
    keys = [k for k in emb if k[0] == method]
    fig, axes = plt.subplots(*shape, figsize=(2.2 * shape[1], 2.2 * shape[0]))
    for a, key in zip(np.ravel(axes), keys):
        scatter(a, emb[key], "partner")
        t = grid.loc[(grid["method"] == method) & (grid["setting"] == key[1]), "trustworthiness"].iloc[0]
        a.set_title(f"{key[1]}\nT = {t:.3f}", fontsize=7)
    np.ravel(axes)[0].legend(frameon=False, fontsize=5, markerscale=2, loc="lower left")
    fig.tight_layout()
    name = f"16_{method.lower().replace('-', '')}_grid"
    fig.savefig(FIG / f"{name}.pdf")
    fig.savefig(FIG / f"{name}.png", dpi=200)

final = [("PCA (PC1, PC2)", pcs[:, :2])] + [(f"{r['method']} ({r['setting']})", emb[(r["method"], r["setting"])])
                                            for _, r in best.iterrows()]
fig, axes = plt.subplots(2, 3, figsize=(7.2, 5.0))
for j, (title, e) in enumerate(final):
    scatter(axes[0, j], e, "injury")
    scatter(axes[1, j], e, "partner")
    axes[0, j].set_title(title, fontsize=7)
axes[0, 0].set_ylabel("coloured by injury")
axes[1, 0].set_ylabel("coloured by crash partner")
h0, l0 = axes[0, 0].get_legend_handles_labels()
h1, l1 = axes[1, 0].get_legend_handles_labels()
fig.legend(h0 + h1, l0 + l1, loc="lower center", ncol=7, frameon=False, fontsize=6, markerscale=2)
fig.tight_layout(rect=(0, 0.05, 1, 1))
fig.savefig(FIG / "16_comparison.pdf")
fig.savefig(FIG / "16_comparison.png", dpi=200)

# Same comparison for one report column: methods as rows
fig, axes = plt.subplots(3, 2, figsize=(3.5, 4.9))
for i, (title, e) in enumerate(final):
    scatter(axes[i, 0], e, "injury")
    scatter(axes[i, 1], e, "partner")
    axes[i, 0].set_ylabel(title.replace(" (", "\n("), fontsize=6)
axes[0, 0].set_title("injury", fontsize=7)
axes[0, 1].set_title("crash partner", fontsize=7)
labels = ["no injury", "injury", "fixed object", "heavy vehicle", "light vehicle", "other/unknown", "VRU"]
fig.legend(h0 + h1, labels, loc="lower center", ncol=4, frameon=False, fontsize=6, markerscale=2,
           handletextpad=0.2, columnspacing=0.8)
fig.tight_layout(rect=(0, 0.07, 1, 1), h_pad=0.4, w_pad=0.4)
fig.savefig(FIG / "16_comparison_column.pdf")
fig.savefig(FIG / "16_comparison_column.png", dpi=200)
