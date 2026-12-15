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

## Interface previews

![RainSense overview](assets/overview-desktop.png)

![RainSense atmospheric overview](assets/overview-motion-desktop.png)

![RainSense prediction studio](assets/predict-mobile.png)

![RainSense data explorer](assets/explore-mobile.png)

## Deployment

The repository includes a minimal `vercel.json` Flask route configuration. Deployment is prepared but not published or verified on Vercel. Use the pinned `requirements.txt` environment, especially scikit-learn `1.6.1`, to preserve compatibility with the committed model pipelines.

## Application

The application is organized around five clear destinations:

- **Overview** — the product purpose, prediction action and research credibility
- **Predict** — simple weather inputs, real historical examples and model prediction
- **Explore** — genuine weather patterns, class balance and held-out observations
- **Research** — plain-English model comparison and scientific evidence
- **About** — methodology, NOAA source, limitations and reproducibility

The experience uses restrained GSAP and ScrollTrigger entrances, an atmospheric node field, genuine Chart.js visualizations and clearly labeled educational algorithm illustrations. Motion respects the user's reduced-motion preference.

Original SVG branding and reusable responsive components are included. The dashboard uses Chart.js and Lucide from licensed CDNs.

## Sources and limitations

Primary data: [NOAA GHCN-Daily](https://www.ncei.noaa.gov/pub/data/ghcn/daily/) station `PK000041640`, DOI [10.7289/V5D21VHZ](https://doi.org/10.7289/V5D21VHZ). This system is a historical-weather research classifier, not an operational forecast. Model persistence compatibility and class imbalance should be considered before academic or operational reuse.
