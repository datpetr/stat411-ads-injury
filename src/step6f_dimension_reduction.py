"""Step 6f: PCA, t-SNE and UMAP on the scaled training design of the selected features (imputed set 1).

PCA is also applied to the test records (fitted on training only). Tables 6f_*.csv, figures step6_features/6f_*.png.
"""
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import umap
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.manifold import TSNE, trustworthiness
from sklearn.metrics import roc_auc_score, silhouette_score
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from feature_tools import design, parallel_analysis, references
from step6_tools import DATA, FIGS, SEED, TABLES

warnings.filterwarnings("ignore")
plt.rcParams.update({"xtick.labelsize": 9, "ytick.labelsize": 9, "axes.labelsize": 10, "axes.titlesize": 10, "figure.titlesize": 12})
GREY, ORANGE = "#b0b0b0", "#ff7f0e"
final = pd.read_csv(TABLES / "6e_wrapper_and_final.csv", index_col=0)
SEL = list(final.index[final.selected])
tr = pd.read_csv(DATA / "step6_features_train.csv"); tr = tr[tr.imp == 1].reset_index(drop=True)
te = pd.read_csv(DATA / "step6_features_test.csv"); te = te[te.imp == 1].reset_index(drop=True)
refs = references(tr)
x_tr, x_te = design(tr, SEL, refs).astype(float), design(te, SEL, refs).astype(float)
sc = StandardScaler().fit(x_tr)  # training mean and SD only
z_tr, z_te = sc.transform(x_tr), sc.transform(x_te)
y = tr.y.to_numpy()
facts = pd.DataFrame([{"features": ", ".join(SEL), "columns": x_tr.shape[1], "records": len(x_tr), "distinct profiles": len(x_tr.drop_duplicates())}])
facts.to_csv(TABLES / "6f_facts.csv", index=False)

# ---------- PCA ----------
pca = PCA().fit(z_tr)
k_pa, eig, cut = parallel_analysis(z_tr, np.random.default_rng(SEED), reps=200)
cum = np.cumsum(pca.explained_variance_ratio_)
rules = pd.DataFrame([{"rule": "80% of variance", "components": int(np.argmax(cum >= 0.8)) + 1}, {"rule": "Kaiser (eigenvalue > 1)", "components": int((eig > 1).sum())},
                      {"rule": "parallel analysis (95th percentile)", "components": k_pa}])
rules.to_csv(TABLES / "6f_pca_rules.csv", index=False)
pd.DataFrame({"component": np.arange(1, len(eig) + 1), "eigenvalue": eig, "parallel 95th": cut, "share": pca.explained_variance_ratio_, "cumulative": cum}).round(4).to_csv(TABLES / "6f_pca_variance.csv", index=False)
k_show = max(k_pa, 3)
load = pd.DataFrame(pca.components_[:k_show].T * np.sqrt(eig[:k_show]), index=x_tr.columns, columns=[f"PC{i + 1}" for i in range(k_show)])
load.round(3).to_csv(TABLES / "6f_pca_loadings.csv")
pcs_tr, pcs_te = pca.transform(z_tr), pca.transform(z_te)
cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
auc_rows = []
for k in sorted({1, 2, 3, k_pa, int((eig > 1).sum()), int(np.argmax(cum >= 0.8)) + 1, z_tr.shape[1]}):
    pipe = make_pipeline(PCA(n_components=k), LogisticRegression(max_iter=2000))
    a = cross_val_score(pipe, z_tr, y, cv=cv, scoring="roc_auc")
    auc_rows.append({"model": f"logistic on first {k} PCs", "CV AUC (training)": a.mean(), "SD": a.std()})
a = cross_val_score(LogisticRegression(max_iter=2000), z_tr, y, cv=cv, scoring="roc_auc")
auc_rows.append({"model": f"logistic on the {z_tr.shape[1]} selected columns", "CV AUC (training)": a.mean(), "SD": a.std()})
pd.DataFrame(auc_rows).round(4).to_csv(TABLES / "6f_pca_models.csv", index=False)

fig, axes = plt.subplots(1, 3, figsize=(13, 3.9))
axes[0].plot(range(1, len(eig) + 1), eig, "o-", color="k", ms=4, label="eigenvalue"); axes[0].plot(range(1, len(eig) + 1), cut, "--", color=GREY, label="parallel analysis 95th")
axes[0].axhline(1, color=GREY, lw=0.8); axes[0].set_xlabel("component"); axes[0].set_ylabel("eigenvalue"); axes[0].set_title("Scree plot"); axes[0].legend(frameon=False, fontsize=8.5)
for lab, col, zo, a_ in [(0, GREY, 1, 0.5), (1, ORANGE, 2, 0.9)]:
    m = y == lab
    axes[1].scatter(pcs_tr[m, 0], pcs_tr[m, 1], s=9, color=col, alpha=a_, zorder=zo, label="injured" if lab else "not injured")
axes[1].set_xlabel(f"PC1 ({pca.explained_variance_ratio_[0]:.0%})"); axes[1].set_ylabel(f"PC2 ({pca.explained_variance_ratio_[1]:.0%})"); axes[1].set_title("Training records on PC1 and PC2"); axes[1].legend(frameon=False, fontsize=8.5)
top = load.iloc[:, 0].abs().sort_values().tail(8).index
axes[2].barh(range(len(top)), load.loc[top, "PC1"], color="#666666"); axes[2].set_yticks(range(len(top))); axes[2].set_yticklabels(top, fontsize=8); axes[2].axvline(0, color="k", lw=0.8)
axes[2].set_xlabel("loading on PC1"); axes[2].set_title("What PC1 measures")
fig.tight_layout(); fig.savefig(FIGS / "6f_pca.png", dpi=150); plt.close(fig)

# ---------- t-SNE and UMAP ----------
rows, embeds = [], {}
for perp in [5, 15, 30, 50]:
    ts = TSNE(n_components=2, perplexity=perp, random_state=SEED, init="pca", max_iter=1000)
    e = ts.fit_transform(z_tr)
    embeds[("t-SNE", f"perplexity {perp}")] = e
    rows.append({"method": "t-SNE", "setting": f"perplexity {perp}", "trustworthiness (k=10)": trustworthiness(z_tr, e, n_neighbors=10), "KL divergence": ts.kl_divergence_,
                 "silhouette (injury)": silhouette_score(e, y)})
for nn in [5, 15, 50]:
    for md in [0.0, 0.1, 0.5]:
        e = umap.UMAP(n_neighbors=nn, min_dist=md, random_state=SEED, n_jobs=1).fit_transform(z_tr)
        embeds[("UMAP", f"n_neighbors {nn}, min_dist {md}")] = e
        rows.append({"method": "UMAP", "setting": f"n_neighbors {nn}, min_dist {md}", "trustworthiness (k=10)": trustworthiness(z_tr, e, n_neighbors=10), "KL divergence": np.nan,
                     "silhouette (injury)": silhouette_score(e, y)})
emb = pd.DataFrame(rows)
emb["trustworthiness (k=10)"] = emb["trustworthiness (k=10)"].round(4)
emb.round(4).to_csv(TABLES / "6f_embeddings.csv", index=False)
best = {m: emb[emb.method == m].sort_values("trustworthiness (k=10)").iloc[-1] for m in ["t-SNE", "UMAP"]}


def grid(method, fname, ncol):
    items = [(k, v) for k, v in embeds.items() if k[0] == method]
    nrow = int(np.ceil(len(items) / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(3.3 * ncol, 3.1 * nrow))
    for ax, ((_, s), e) in zip(np.ravel(axes), items):
        for lab, col, zo, a_ in [(0, GREY, 1, 0.5), (1, ORANGE, 2, 0.9)]:
            m = y == lab
            ax.scatter(e[m, 0], e[m, 1], s=5, color=col, alpha=a_, zorder=zo)
        t = float(emb[(emb.method == method) & (emb.setting == s)]["trustworthiness (k=10)"].iloc[0])
        ax.set_title(f"{s}\ntrustworthiness {t:.3f}", fontsize=9); ax.set_xticks([]); ax.set_yticks([])
    for ax in np.ravel(axes)[len(items):]:
        ax.axis("off")
    fig.suptitle(f"{method} of the training records (orange = injured, grey = not injured)")
    fig.tight_layout(); fig.savefig(FIGS / fname, dpi=140); plt.close(fig)


grid("t-SNE", "6f_tsne.png", 4)
grid("UMAP", "6f_umap.png", 3)

# ---------- does a map help a model? UMAP has no stable transform: only PCA is applied to the test set ----------
pd.DataFrame([{"PCA components (parallel analysis)": k_pa, "test records projected with the training PCA": len(pcs_te),
               "test PC1 mean": pcs_te[:, 0].mean(), "train PC1 mean": pcs_tr[:, 0].mean()}]).round(3).to_csv(TABLES / "6f_pca_test_projection.csv", index=False)
pd.set_option("display.width", 220, "display.max_columns", 30)
print(facts.to_string(index=False)); print(rules.to_string(index=False)); print(load.round(2).to_string()); print(pd.DataFrame(auc_rows).round(3).to_string(index=False)); print(emb.round(3).to_string(index=False))
