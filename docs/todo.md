# TODO: fixes after the lecture review (15 December 2026)

Source: review of the 14 lecture decks in `lectures/pdf/` against the report, `docs/conclusions/` and the code.
Report deadline: 27 December 2026, 11:59 p.m. (ODTUClass-Turnitin). Page limit: 5 to 8; the report was **at 8** before the edits, so every addition needs a cut elsewhere.
Status updated after the grammar pass on `methods.md` and `results.md` (grammar only; wording and numbers kept).

## Done

- [x] **Grammar and spelling pass** on `methods.md` and `results.md` (no typos left in a spell check).
- [x] **Likelihood-ratio sentence** (`results.md`, Models): now says it rejects the intercept-only model.
- [x] **"Central linear theorem"** -> "central limit theorem".
- [x] **Methods "10 runs ... 20 datasets"**: now 20 datasets of 10 sequential cycles, PMM with 5 donors.
- [x] **Selection before CV** stated as the main limitation (`methods.md`, last paragraphs).
- [x] **LDA caveat** (dummies, normality check not needed) and **Boruta as a secondary check** are in `methods.md`.
- [x] **Test-set injuries** now say 36 (was 46); **S^2 = 11.1** no longer in the text.
- [x] **Durbin-Watson reading** now says 1.93 means no autocorrelation.

## Still open: report text

- [ ] **Durbin-Watson, second half.** Cite the runs test (p = 0.013, Waymo 0.002) and the injury share drifting 12.5% to 7.5% to 12.9% as the dependence evidence, and say that record order is only a proxy for time.
- [ ] **Remove the leftover "Varely, varely I tell ..." sentence** (`results.md`, Exploratory Analysis). Also, "the same pattern repeats in the archive file where night OR is 0.92" contradicts the number: the night effect did not replicate.
- [ ] **Imputed sets, second half.** Methods now give 20 datasets and the 5 training-only sets. Still to say: the confirmatory tests use the 20 full-data sets, the models use the 5 training sets, and leaving the outcome out can weaken the links between imputed variables and injury.
- [ ] **UMAP and t-SNE settings are wrong in `methods.md`.** The code (`step6i_dimension_reduction.py`) used perplexity 5, 15, 30, 50 and UMAP n_neighbors 5, 15, 50 with min_dist 0, 0.1, 0.5. The text lists perplexity 5, 15, 30 and n_neighbors 5, 15, 30, 50.
- [ ] **Selection limitation wording.** `methods.md` says the selection worked on "the whole dataset"; it used the whole training set (1,372 records, 142 injured). Also add the earlier leak: the EDA and confirmatory tests used all records, so the choice of candidate features (night band, dropped columns) was not blind to the test set.
- [ ] **Unfinished sentence** at the end of the "Test set" paragraph (`results.md`): it stops at "where test $\kappa$".
- [ ] **Unclear or duplicated wording** (content, not grammar): "have deem relation" (Exploratory Analysis); "ticket column" (probably "tick", Data cleaning); "Crashes a little bit more older vehicles" has no verb (Confirmatory results); "Next just by accident ..." repeats the sentence before it (Handling missing data).
- [ ] **Created gaps.** The report never says that 7% of each predictor was deleted at random (`src/02b_create_gaps.py`, seed 411; the data had only 146 real gaps, 0.6%). This item was taken off the list on purpose; the report still does not mention it. Decide whether to state it (guideline B allows created gaps).

## Still open: metrics and caveats

- [ ] **Report average precision (PR-AUC).** Already in `reports/tables/8c_test_scores.csv`: final model "Ridge, Full" 0.221, against a base rate of 36/344 = 10.5%. Add one column or sentence.
- [ ] **Interpret Cohen's kappa.** CV 0.09 to 0.12 and test 0.12 to 0.15 for the Full models are "slight" agreement (Landis-Koch, below 0.20): say that the classifier is weak. Do not describe the whole test table as 0.12 to 0.15 (All-candidates and PCA/FAMD rows are 0.05 to 0.13).
- [ ] **Consider MCC** (lecture 8, slide 64). Not computed; needs a small change to `step8c_test.py` and a rerun of that script only.

## Optional (not applied from the lectures)

- [ ] Nogueira stability index for feature selection (lecture 5, slide 20); now only selection frequency over 5 imputed sets.
- [ ] Group lasso for the dummy levels (lecture 7, slide 106).
- [ ] PLS as a supervised alternative to PCA (lecture 6).
- [ ] Undersampling or ADASYN in the imbalance comparison (lecture 9).
- [ ] PMM with k = 10 (lecture 4, slide 47; the code uses 5).
- [ ] Exact (Clopper-Pearson) interval for the parking lot, 1 injury in 125 (lecture 8, slides 46 to 49).
- [ ] Quantify the selection-before-CV effect: repeat the filter and AIC selection inside each outer fold for the Ridge model (training data only) and compare with the CV AUC of 0.705. No change to the test set or final model.

## Before submitting

- [ ] Rebuild `report/build/report.pdf` and confirm it is at most 8 pages, Times New Roman 12 pt, table headings above tables, figure captions below figures.
- [ ] Check the AI-tools statement (`ai_tools.md`) still matches what was done.
- [ ] Turnitin similarity below 30%.
