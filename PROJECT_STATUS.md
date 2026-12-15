# RainSense AI — Project Status

**Last updated:** 2026-12-16
**Published checkpoint:** `735807a`

## Research and data

- NOAA GHCN-Daily station `PK000041640` (Lahore), with source and checksum recorded in `data/raw/provenance.json`.
- 16,299 unique observation dates; 6,244 complete daily readings; 3,850 eligible next-day classification samples.
- Six current-day features and a next-calendar-day rainfall target (threshold: 0.1 mm).
- Two split-boundary rows are purged so target dates cannot overlap the next partition.
- Chronological partitions: **2,694 train / 576 validation / 578 test** (3,848 total).
- Missing weather observations are not imputed as zero; observation gaps are not bridged.

## Preserved experiment

- Four committed classifiers: Decision Tree, Gaussian Naive Bayes, Support Vector Machine and Multi-Layer Perceptron.
- `results/model_results.json` is the authoritative metric source; saved models remain in `models/`.
- Gaussian Naive Bayes was selected on validation rainfall F1 (0.3913). Its held-out test results are accuracy 0.8253, precision 0.2826, recall 0.4262 and F1 0.3399.
- The original executed training evidence remains in Git history at `9b25037`. The current `notebooks/rainfall_analysis_executed.ipynb` is artifact inspection; training code is separate.
- Training and Colab reproduction outputs are isolated in `results/reproduction/` and `models/reproduction/` to protect committed results and models.
- No model retraining, NOAA recollection or evaluation-result edits are part of the current application release.

## Application

- Flask backend and existing prediction, evaluation, dataset and trend contracts remain in place.
- The application has Overview, Predict, Explore, Research and About destinations.
- Current work adds four-model inference, one-observation comparisons, model-specific explanations, an interactive research walkthrough, and the verified dataset funnel.
- SVM responses use the actual decision margin; no probability is inferred from it.
- The application is an academic historical classifier, not an operational forecast.

## Runtime and validation

- Runtime target: Python 3.12.10, scikit-learn 1.6.1.
- The compatible environment is being prepared for model deserialization and test verification.
- Automated and browser checks for the current changes remain in progress.
- Deployment is configured but has not been published or verified.

## Academic documentation

- `docs/ACADEMIC_REPORT.md` — objectives, data provenance, preprocessing, experiment, measured metrics, limitations and reproducibility.
- `docs/AUDIT_REPORT.md` — data integrity audit.
- `docs/TRAINING_GUIDE.md` — model training and evaluation workflow.
- `README.md` — local setup, API and project results.
