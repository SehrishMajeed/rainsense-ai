# RainSense AI

<img src="assets/rainsense-logo.svg" width="96" alt="RainSense AI raindrop neural-network logo">

**Next-Day Rainfall Prediction Using Machine Learning and Neural Networks**

RainSense AI is a reproducible academic classifier for Lahore, Pakistan. It uses authentic NOAA GHCN-Daily observations and committed trained pipelines to predict whether measurable rainfall (at least 0.1 mm) occurs on the next calendar day.

## Actual artifacts

- Station: `PK000041640`, Lahore, Pakistan
- Usable samples: **3,850**
- Date range: **1957-07-01 to 2026-12-06**
- Class distribution: **3,548 no-rain / 302 rain**
- Chronological partitions: **2,694 train / 576 validation / 578 test**
- Selected model: **Gaussian Naive Bayes**
- Test accuracy: **0.8253**
- Test precision: **0.2826**
- Test recall: **0.4262**
- Test F1: **0.3399**

## Model comparison

| Model | Validation accuracy | Validation precision | Validation recall | Validation F1 |
|---|---:|---:|---:|---:|
| Decision Tree | 0.7222 | 0.1975 | 0.5161 | 0.2857 |
| Gaussian Naive Bayes | 0.8056 | 0.2951 | 0.5806 | 0.3913 |
| Support Vector Machine | 0.7274 | 0.2404 | 0.7097 | 0.3592 |
| Multi-Layer Perceptron | 0.8906 | 0.4545 | 0.0806 | 0.1370 |

The Gaussian Naive Bayes pipeline was selected using validation rainfall F1. The test confusion matrix is `[[451,66],[35,26]]`: true negatives, false positives, false negatives and true positives.

## Run locally

```powershell
python -m venv .venv
.\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt
.\\.venv\\Scripts\\python.exe app.py
```

Open `http://127.0.0.1:5000`.

Tests:

```powershell
.\\.venv\\Scripts\\python.exe -m pytest -q
```

## Reproduction

The application and analysis notebook consume committed artifacts. They do not retrain models or recollect weather data.

- Dataset: `data/processed/rainfall_classification_v2.csv`
- Trained models: `models/*.pkl`
- Evaluation: `results/model_results.json`
- Figures: `results/figures/`
- Artifact notebook: `notebooks/rainfall_analysis_executed.ipynb`
- Audit: `docs/AUDIT_REPORT.md`
- Training guide: `docs/TRAINING_GUIDE.md`

## API

- `GET /api/health`
- `GET /api/dataset`
- `GET /api/evaluation`
- `GET /api/annual-trends`
- `GET /api/test-samples`
- `GET /api/models`
- `POST /api/predict`
- `POST /api/predict-test`

## Frontend

The dashboard provides Overview, Data Explorer, Model Lab, Prediction Studio and Methodology sections. It includes original SVG branding, responsive layouts, annual precipitation and class charts, test metric visualizations, confusion matrices, held-out historical observations and real prediction inference.

## Sources and limitations

Primary data: [NOAA GHCN-Daily](https://www.ncei.noaa.gov/pub/data/ghcn/daily/) station `PK000041640`, DOI [10.7289/V5D21VHZ](https://doi.org/10.7289/V5D21VHZ). This system is a historical-weather research classifier, not an operational forecast. Model persistence compatibility and class imbalance should be considered before academic or operational reuse.
