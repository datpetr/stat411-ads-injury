\FloatBarrier

# Conclusion

Reported injury in ADS crashes is linked mainly to the crash partner (vulnerable road users),
the number of contact areas and the place (fewer injuries in parking lots). These links held in
the single tests, in the archive file and in the logistic model; night appeared only in the
current file. Penalties improved calibration, while class balancing, feature selection and
dimension reduction did not improve ranking. The final Ridge model describes risk sensibly but
is a modest classifier (test AUC 0.66; it finds half of the injuries at a specificity of 0.72).

The main limitations are that only reported crashes are covered, under rules that depend partly
on severity [2]; contact areas are partly a result of severity; 51 reports mark the ADS as
"Verified Not Engaged" at impact; records from the same company are not independent; parking
lots and the test set hold few injuries; and predicted probabilities are too extreme on new
data. The results are associations, not causes.
