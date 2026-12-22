# Methods and derivations

Every method follows the same template: **problem → equation → assumptions → why this choice → how it was validated → limits.**
Sections are added only when the method is built and measured (design ≠ implementation ≠ validation).

---

## 1. Evaluation metrics under class imbalance

**Problem.** Laundering is rare: 5,177 of 5,078,345 transactions (0.102%, about 1 in 981). A model that always predicts "clean" scores 99.9% accuracy while catching zero laundering:

$$\text{Accuracy} = \frac{TP + TN}{TP + TN + FP + FN}$$

With TP = 0, FN = 5,177, TN = 5,073,168, FP = 0:

$$\text{Accuracy} = \frac{0 + 5{,}073{,}168}{5{,}078{,}345} = 0.999 \approx 99.9\%$$

When one class is rare, accuracy is dominated by the huge, easy class. So accuracy is not used anywhere in this project.

**Equations.**

$$\text{Precision} = \frac{TP}{TP + FP} \qquad \text{Recall} = \frac{TP}{TP + FN}$$

$$F_1 = \frac{2 \cdot P \cdot R}{P + R}$$

$$\text{PR-AUC (Average Precision)} = \sum_n \left(R_n - R_{n-1}\right) P_n$$

- **Precision** answers the analyst's question: of the alerts we raised, how many were real?
- **Recall** answers the regulator's question: of all the laundering, how much did we catch?

**Why F1 and not a normal average.** Take a model that raises one alert and it is correct: P = 1, R = 0.01.

- Normal average: (1 + 0.01) / 2 = 0.505, which looks decent but the model is useless.
- F1: 2 × 0.01 × 1 / (0.01 + 1) = 0.0198, which tells the truth.

The harmonic mean is pulled towards the smaller value, so a model only scores well when **both** precision and recall are high.

**Why PR-AUC and not ROC-AUC.** ROC plots recall against the false positive rate:

$$\text{FPR} = \frac{FP}{FP + TN}$$

TN is huge (millions of clean payments), so FPR stays tiny even when false alarms are massive. Example: with 1,000,000 clean payments, an FPR of only 1% is 10,000 false alerts. Against about 1,000 real cases, at most about 1 in 11 alerts would be real, yet ROC-AUC can still look excellent. Precision has no TN in it, so PR-AUC shows the real picture. A random model scores PR-AUC ≈ 0.001 here (the laundering rate), not 0.5.

**Assumptions.** The labels are correct; laundering is the positive class; one transaction is scored at a time.

**Validated by.** Minority-class F1 and PR-AUC are reported as the mean ± standard deviation over 5 random seeds, the same format as the IBM AMLworld paper, so results are directly comparable.

**Limits.** F1 depends on the chosen threshold (see section 5). All results are on a synthetic benchmark, not real bank data.

---

## 2. The base-rate effect on precision

**Problem.** A detector that "catches 90% of laundering with only 1% false alarms" sounds excellent. How many of its alerts are actually real?

**Derivation.** Let N be the number of transactions, π the share that are laundering (prevalence), TPR the recall and FPR the false positive rate.

- Laundering transactions: $N\pi$, so $TP = N \cdot TPR \cdot \pi$
- Clean transactions: $N - N\pi = N(1 - \pi)$, so $FP = N \cdot FPR \cdot (1 - \pi)$

$$\text{Precision} = \frac{TP}{TP + FP} = \frac{N \cdot TPR \cdot \pi}{N \cdot TPR \cdot \pi + N \cdot FPR \cdot (1 - \pi)}$$

N cancels:

$$\boxed{\text{Precision} = \frac{TPR \cdot \pi}{TPR \cdot \pi + FPR \cdot (1 - \pi)}}$$

**Worked example** with this dataset: π = 0.00102, TPR = 0.9, FPR = 0.01.

$$\text{Precision} = \frac{0.9 \times 0.00102}{0.9 \times 0.00102 + 0.01 \times (1 - 0.00102)} = \frac{0.000918}{0.0109} \approx 0.084$$

Only about **1 in 12 alerts is real**.

**Why it matters.** When π is tiny, the term $FPR \cdot (1 - \pi)$ dominates the denominator, because $(1 - \pi) \approx 1$ multiplies a very large number of clean transactions. Even a small false positive rate swamps the real cases. This is why the project optimises precision and analyst time, not recall alone (see the decision layer, week 4).

---

## 3. Time-based split and leakage

**Problem.** The model must be judged the way it will be used: trained on the past, then scoring payments it has never seen.

**Method.** Transactions are sorted by timestamp and split by transaction order, the same protocol as the IBM AMLworld paper:

| Part | Share | Role |
|---|---|---|
| Train | first 60% | the model learns from it |
| Validation | next 20% | choose the threshold and settings |
| Test | last 20% | report the final score, once |

**Why not a random split.** A random split mixes days, so the model could train on payments from 9 September and be tested on payments from 2 September. Two things go wrong:

- **The future leaks into the past.** Laundering patterns run over several days; if part of a pattern is in training, the model has already seen the scheme it is "predicting".
- **Scores look better than reality.** The model is graded on a world it has partly seen.

This is **data leakage**: information the model would not have in real use sneaks into training.

**Rule.** The calendar date itself is never used as a feature (see section 4). Time patterns such as the hour of day are allowed.

**Observed.** The laundering rate rises over time (train 0.075%, validation 0.107%, test 0.113% without the tail), so the future does not look exactly like the past. A random split would hide this.

---

## 4. The tail artefact

**How it was found.** Before splitting, transactions and laundering were counted per day.

**What it showed.** From 1 to 10 September there are roughly 200,000–1,100,000 transactions per day with a laundering rate of 0.03–0.21%. From 11 to 18 September normal activity stops: only **1,108 transactions remain, and 655 of them (59%) are laundering**, with daily rates of 57–73%.

**Why it matters.** All 1,108 tail rows fall in the test set and hold 36% of its laundering. A model can learn "late date means laundering" and score well for a meaningless reason. In the tail the baseline catches 29% of laundering; on normal days, 17%.

**Decision.** The date is never a feature, and every result is reported twice:

| Evaluation | F1 (5 seeds) | PR-AUC |
|---|---|---|
| Standard protocol (with tail) | 18.3 ± 1.1 | 9.6 |
| Clean (tail excluded) | 11.6 ± 1.1 | 5.0 |

The tail inflates F1 by about 58% (18.3 / 11.6 ≈ 1.58).

---

## 5. Threshold selection

**Problem.** The model outputs a score between 0 and 1; an alert is raised when the score is above a threshold. F1 depends on that choice.

**Method.** The threshold is chosen on the **validation** set only: compute precision and recall at every possible threshold (the precision-recall curve), take the threshold with the best F1, then apply it to the test set **once**.

**Why.** Choosing the threshold on the test set would tune the result to the test data, which is cheating: the reported score would be higher than what the model achieves on new data.

**Note on class weighting.** A first version used `scale_pos_weight` to weight the rare class. Combined with categorical features it pushed some trees to extreme values: 43,623 validation rows were scored ≥ 0.99, the log-loss was 0.55, and the best model had only one tree. Removing the weighting fixed it (log-loss 0.0059, mean score 0.00083 close to the true rate 0.00107). Class imbalance is handled by the threshold and, from week 4, by calibration and cost-based thresholds.

**Limits.** The best-F1 threshold treats a missed case and a false alarm as equally costly. In a bank they are not; week 4 replaces it with thresholds derived from the cost of each mistake.
