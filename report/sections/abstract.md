# Abstract

It was studied which crash circumstances are related to observed injury in crashes with focus on
self-driving vehicles, utilizing reports that companies sent to the U.S. National Highway Traffic
Safety Administration (NHTSA). After cleaning, the data have 1,744 records; injury status has 1,716 observations, and 178 (10.4%) report an injury. Logistic regression demonstrates that injury mostly appears with vulnerable road users (adjusted odds ratio 11.1) and when two or more parts of a vehicle (such as the front, side or rear) were struck: about 3 times higher odds, whether this was the unmanned car (3.2) or the other party (3.5), and less common in parking lots (0.09). A Ridge model on seven chosen features provided an AUC of 0.66 on a held-out test set (0.70 in cross-validation, 0.71 in a NHTSA's older archive file); Lasso, Elastic Net, class balancing and dimension reduction did not better it. These are connections among observed crashes, not causes or crash rates.
