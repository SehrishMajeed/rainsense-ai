# RainSense AI: Next-Day Rainfall Classification for Lahore

## Abstract

RainSense AI investigates whether current-day surface weather observations can classify measurable rainfall on the next calendar day in Lahore, Pakistan. The study uses NOAA Global Historical Climatology Network Daily (GHCN-Daily) observations from station PK000041640, applies transparent completeness and next-day-label rules, and compares four trained classifiers. Gaussian Naive Bayes was selected using validation rainfall F1. Its held-out test results are reported separately. This is a retrospective, single-station academic experiment, not an operational weather forecast.

## Problem and objectives

Rainfall affects transport, agriculture and daily planning. The project asks a bounded machine-learning question: given a complete day's maximum and minimum temperatures, temperature range, precipitation and seasonal position, can a classifier identify whether measurable rain (at least 0.1 mm) was recorded on the next calendar day?

Objectives:

1. Use genuine, traceable weather observations rather than synthetic examples.
2. Preserve temporal order and prevent next-day labels from crossing evaluation partitions.
3. Compare at least three classification methods against simple baselines.
4. Report accuracy, precision, recall, F1 and confusion matrices, with emphasis on the imbalanced rain class.
5. Make the evidence, assumptions and limitations inspectable.

## Data source and collection

The source is NOAA NCEI GHCN-Daily station **PK000041640** (Lahore, Pakistan; approximately 31.55° N, 74.33° E). The raw station record contains **16,299 unique observation dates**. Provenance, retrieval metadata and the raw-file SHA-256 are stored in `data/raw/provenance.json`.

The data funnel is:

| Stage | Count | Rule |
|---|---:|---|
| Unique NOAA observation dates | 16,299 | Parsed station dates |
| Complete daily readings | 6,244 | PRCP, TMAX and TMIN all present |
| Eligible next-day classification samples | 3,850 | A valid next-calendar-day PRCP label exists |
| Samples used in partitions | 3,848 | Two split-boundary rows purged to prevent target overlap |

The eligible sample range is 1957-07-01 through 2026-12-06. Missing observations are excluded, never interpreted as zero, and date gaps are not bridged.

**Source citation:** Menne, M. J., Durre, I., Vose, R. S., Gleason, B. E., & Houston, T. G. (2012). *An Overview of the Global Historical Climatology Network-Daily Database*. Journal of Atmospheric and Oceanic Technology, 29, 897–910. https://doi.org/10.1175/JTECH-D-11-00103.1. NOAA dataset DOI: https://doi.org/10.7289/V5D21VHZ.

## Preprocessing and target

NOAA stores the relevant source measurements in tenths of their physical units. Preprocessing converts precipitation to millimetres and temperatures to degrees Celsius. Six predictors use only the current observation date:

1. TMAX — maximum temperature (°C)
2. TMIN — minimum temperature (°C)
3. TEMP_RANGE — TMAX minus TMIN (°C)
4. PRCP — precipitation (mm)
5. SEASON_SIN — sine encoding of day of year
6. SEASON_COS — cosine encoding of day of year

The binary target is `NEXT_DAY_RAIN`: 1 when precipitation on the **next calendar day** is at least 0.1 mm; otherwise 0. The positive class has 302 samples (7.84%); the negative class has 3,548 (92.16%). The original processed dataset is retained at `data/processed/rainfall_classification_v2.csv`.

## Experimental design

The experiment is chronological, with no shuffle. Nominal 70% and 85% cut points are applied to the 3,850 ordered records. The record immediately before each validation/test boundary is excluded because its next-day target falls on the first observation date of the following partition.

| Partition | Samples | Observation-date range |
|---|---:|---|
| Train | 2,694 | 1957-07-01 – 2010-06-11 |
| Validation | 576 | 2010-06-17 – 2013-01-14 |
| Test | 578 | 2013-01-16 – 2026-12-06 |

The two purged dates are 2010-06-16 and 2013-01-15. The last training label date (2010-06-12) precedes validation; the last validation label date (2013-01-15) precedes test. The training code and Colab notebook assert these boundaries. Validation selects the model; the test partition is reserved for final evaluation.

## Classifiers

All four saved models are used directly by the application; no model is retrained at app startup.

### Decision Tree

An entropy-based tree recursively chooses feature thresholds that separate the classes. The trained tree uses depth and minimum-leaf constraints plus balanced class weights. Its prediction explanation follows the actual saved tree's branch path for the selected observation.

### Gaussian Naive Bayes

The classifier estimates a Gaussian distribution for each feature within each class, then combines class priors and feature likelihoods to compare rain and no-rain evidence. Its feature-evidence display is calculated from the saved model's class means, variances and priors.

### Support Vector Machine

An RBF-kernel SVM learns a nonlinear decision boundary after standardizing features. The saved SVC was not trained with probability estimation enabled. The application reports its actual class and signed `decision_function` margin; it does **not** convert that margin into a probability.

### Multi-Layer Perceptron

The MLP uses six inputs, hidden layers of 64 and 32 ReLU units, and one sigmoid output unit for the binary target. Features are standardized in the saved pipeline. The UI distinguishes the one output unit from the two possible classes.

## Baselines and validation comparison

The majority-class baseline always predicts no rain. Rainfall persistence predicts tomorrow's class from whether today's precipitation reaches 0.1 mm. Metrics below are from the committed `results/model_results.json`; precision, recall and F1 refer to the rain class.

| Validation model | Accuracy | Precision | Recall | F1 | Confusion matrix (TN, FP; FN, TP) |
|---|---:|---:|---:|---:|---|
| Decision Tree | 0.7222 | 0.1975 | 0.5161 | 0.2857 | [[384, 130], [30, 32]] |
| Gaussian Naive Bayes | 0.8056 | 0.2951 | 0.5806 | **0.3913** | [[428, 86], [26, 36]] |
| Support Vector Machine | 0.7274 | 0.2404 | **0.7097** | 0.3592 | [[375, 139], [18, 44]] |
| Multi-Layer Perceptron | **0.8906** | **0.4545** | 0.0806 | 0.1370 | [[508, 6], [57, 5]] |
| Majority-class baseline | 0.8924 | 0.0000 | 0.0000 | 0.0000 | [[514, 0], [62, 0]] |
| Rainfall-persistence baseline | 0.8351 | 0.2911 | 0.3710 | 0.3262 | [[458, 56], [39, 23]] |

Gaussian Naive Bayes was selected because it achieved the strongest validation rain F1 (0.3913), not because it maximized accuracy. The MLP's high accuracy but low rain recall illustrates why accuracy alone is misleading for this imbalanced dataset. The selected model's F1 exceeds the persistence baseline on validation; this does not establish operational forecasting skill.

## Held-out test result

The selected Gaussian Naive Bayes model produced these recorded test results:

| Accuracy | Precision | Recall | F1 |
|---:|---:|---:|---:|
| 0.8253 | 0.2826 | 0.4262 | 0.3399 |

Confusion matrix: **[[451, 66], [35, 26]]** — 451 correctly classified dry days, 66 false rain alerts, 35 missed rain days and 26 correctly detected rain days. This test result is not used to select the model. The other three models' reported comparison matrices are validation results; no test metrics for them are inferred or fabricated.

## Limitations

- One station and a long, uneven record do not represent all Lahore weather or other locations.
- NOAA observation coverage is incomplete and non-uniform; sums of available precipitation are not complete annual totals.
- Rain is rare in the eligible sample, so class-specific errors matter and aggregate accuracy can mislead.
- These classifiers use six current-day features and a retrospective label; they do not incorporate a live numerical weather prediction model.
- Model outputs are not calibrated operational probabilities. A classifier label or SVM decision margin is not a forecast guarantee.
- The held-out test result is a single historical period and does not establish future performance under changing climate or measurement practices.

## Reproducibility and artifact integrity

The pinned environment targets Python 3.12 and scikit-learn 1.6.1, matching the serialized model artifacts. Run the application with `python app.py` and tests with `python -m pytest -q`. The training script and `notebooks/model_training_colab.ipynb` are the reproducible training path; by default, new runs write to `results/reproduction/` and `models/reproduction/` so committed evidence remains intact. Training was not run as part of this release.

`results/model_results.json` remains the authoritative evaluation record. The original executed training/evaluation evidence is retained in Git history at commit `9b25037`; `notebooks/rainfall_analysis_executed.ipynb` is the separate artifact-inspection notebook and does not retrain. Saved models remain in `models/`.
