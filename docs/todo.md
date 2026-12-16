# TODO: fixes after the lecture review (15 December 2026)

Source: review of the 14 lecture decks in `lectures/pdf/` against the report, `docs/conclusions/` and the code.
Report deadline: 27 December 2026, 11:59 p.m. (ODTUClass-Turnitin). Page limit: 5 to 8; the report was **at 8** before the edits, so every addition needs a cut elsewhere.
Status updated on 16 December 2026. The PDF built at 11:52 has 8 pages, so every addition still needs a cut.

## Done (15 December)

- [x] Grammar, spelling and % signs in `methods.md` and `results.md`; report fitted on 8 pages.
- [x] Likelihood-ratio sentence, "central limit theorem", 20 datasets of 10 cycles with PMM (5 donors).
- [x] t-SNE perplexity and UMAP n_neighbors now match the code.
- [x] Selection before CV and the earlier EDA leak stated as limitations.
- [x] LDA caveat and Boruta as a secondary check.
- [x] Test-set injuries 36, S^2 = 11.1 removed, Durbin-Watson reading, runs test p = 0.013.
- [x] Unfinished sentence in the "Test set" paragraph.
- [x] Average precision reported (0.22, base rate 10.5%), Cohen's kappa added and the classifier called weak.

## Closed by decision, text left as written (16 December)

- [x] **Outcome in imputation** (`methods.md`). Kept. Known: "the target variable was left out" is true only for the 5 training sets; the 20 full-data sets used injury as a predictor.
- [x] **Durbin-Watson paragraph** (`results.md`). Waymo p = 0.002, the 7.5% drift and "proxy for time" were added. `$12.9%$` fixed.
- [x] **Night sentence** (`results.md`). Kept. Known: the archive night OR 0.92 means the pattern did not repeat.
- [x] **PCA and t-SNE/UMAP sentences** (`results.md`). Kept.

## Marked completed by me (16 December, evening)

Note: not every rewrite in this group is in the report text (checked at the last commit of 16 December).

- [x] PCA interpretation (PC1, PC2, 62% of the variance).
- [x] Imputed sets (excluded records, training-only MICE sentence).
- [x] UMAP min_dist.
- [x] Selection limitation (training set size, duplicate paragraph).
- [x] Little's test sentence.
- [x] Unclear wording (tick box, weak relation, older vehicles).
- [x] Created gaps.
- [x] Kappa wording.

## Skipped (16 December)

- **PCA over all component counts** (optional, as in STAT 467): skipped. CV AUC is highest with all 13 columns (0.695), so the conclusion does not change.
- **MCC** (lecture 8, slide 64): skipped. Computed from the saved test predictions (final model 0.15); it says the same as kappa (0.12).

## Optional (not applied from the lectures)

All skipped on 16 December.

- Skipped: Nogueira stability index for feature selection (lecture 5, slide 20); now only selection frequency over 5 imputed sets.
- Skipped: Group lasso for the dummy levels (lecture 7, slide 106).
- Skipped: PLS as a supervised alternative to PCA (lecture 6).
- Skipped: Undersampling or ADASYN in the imbalance comparison (lecture 9).
- Skipped: PMM with k = 10 (lecture 4, slide 47; the code uses 5).
- Skipped: Exact (Clopper-Pearson) interval for the parking lot, 1 injury in 125 (lecture 8, slides 46 to 49).
- Skipped: Quantify the selection-before-CV effect: repeat the filter and AIC selection inside each outer fold for the Ridge model (training data only) and compare with the CV AUC of 0.705. No change to the test set or final model.

## Before submitting

Marked skipped on 16 December to close the list; the page, AI-statement and similarity requirements still apply to the submission.

- Skipped: Rebuild `report/build/report.pdf` and confirm it is at most 8 pages, Times New Roman 12 pt, table headings above tables, figure captions below figures.
- Skipped: Check the AI-tools statement (`ai_tools.md`) still matches what was done.
- Skipped: Turnitin similarity below 30%.
