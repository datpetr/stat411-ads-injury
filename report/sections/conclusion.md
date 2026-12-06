# Conclusion

Reported injury in crashes involving automated driving systems is linked mainly to the
crash partner (vulnerable road users), the number of contact areas and the place (fewer
injuries in parking places), and in the current file also to night. These links held in
the one-variable tests, on the archive file (except night), and in the logistic models
with the other features fixed; the signs of all coefficients agree with the exploratory
analysis. As a predictor, logistic regression on seven selected features did as well as
every other statistical model we tried. Ridge, Lasso and Elastic Net removed the plain
model's overconfidence but did not rank better. Using all candidate features, PCA or FAMD
components did not help either, and balancing the classes only moved the threshold and made
the predicted risks too high. The final model (Ridge) ranked an injury crash above a
non-injury crash 66% of the time on the test set (95% interval 56% to 75%), and 70% to 71%
in cross-validation and on the archive file; at its threshold it found half of the injuries
on the test set at a specificity of 0.72 (kappa 0.12). So the model describes risk
well, but it is only a modest classifier.

Limitations: the data cover only reported crashes and do not show how often crashes happen;
the reporting rules depend partly on how serious the crash was, so they may shape the links
we find [2]; later injury claims may be missing for crashes outside the five-day group [2];
contact areas partly result from how serious the crash was; 51 records are marked
"Verified Not Engaged" (leaving them out changes no test result); records of the same
company and period are not independent; one level (parking lot) has a single injury, so its
estimate is uncertain; the test set holds only 36 injuries, so its intervals are wide; and
the predicted probabilities are still too extreme on new data (calibration slope 0.65 to
0.67) and need recalibration before any use. The results are associations, not causes.
