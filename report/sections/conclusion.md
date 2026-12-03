# Conclusion

Reported injury in crashes involving automated driving systems is linked mainly to the
crash partner (vulnerable road users), the number of contact areas and the place (fewer
injuries in parking places), and in the current file also to night. These links held in
the one-variable tests, on the archive file (except night), and in the logistic models
with the other features fixed. As a predictor, the simple logistic model with five features
did as well as any other: on unseen records it ranks an injury crash above a non-injury
crash about 69% of the time and finds half of the injuries at specificity 0.75. Penalized
models fixed overfitting but did not rank better, and balancing the classes did not help
once the threshold was tuned; it only made the predicted risks too high.

Limitations: the data cover only reported crashes and do not show how often crashes happen;
the reporting rules depend partly on how serious the crash was, so they may shape the links
we find [2]; later injury claims may be missing for crashes outside the five-day group [2];
contact areas partly result from how serious the crash was; 51 records are marked
"Verified Not Engaged" (leaving them out changes no test result, and the test AUCs by at
most 0.011); the test set holds only
36 injuries, so its intervals are wide; and the predicted probabilities need recalibration
before any use. The results are associations, not causes.
