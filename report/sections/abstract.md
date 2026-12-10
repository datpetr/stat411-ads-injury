# Abstract

We study which crash circumstances are linked to reported injury in crashes involving
self-driving vehicles, using reports that companies sent to the U.S. National Highway Traffic
Safety Administration (NHTSA). After cleaning, the data have 1,744 records; injury status is
known for 1,716, and 178 (10.4%) report an injury. Logistic regression shows that injury is
more common with vulnerable road users (adjusted odds ratio 11.1) and with two or more contact
areas (3.2 to 3.5), and less common in parking lots (0.09). A Ridge model on seven selected
features reached an AUC of 0.66 on a held-out test set (0.70 in cross-validation, 0.71 on a
second file); Lasso, Elastic Net, class balancing and dimension reduction did not improve it.
These are links among reported crashes, not causes or crash rates.
