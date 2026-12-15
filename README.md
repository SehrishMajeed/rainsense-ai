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
- Partition boundary rows purged: **2** (next-day labels do not cross partitions)
- NOAA data funnel: **16,299 dates → 6,244 complete days → 3,850 eligible samples → 3,848 experimental samples**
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
SVM inference reports its actual decision margin; it does not invent a probability. All classifier scores are research outputs, not calibrated operational forecast probabilities.

## Run locally

```powershell
uv python install 3.12.10
uv venv --python 3.12.10 .venv
uv pip install --python .venv\\Scripts\\python.exe -r requirements.txt
.venv\\Scripts\\python.exe app.py
```

Open `http://127.0.0.1:5000`.

Tests:

```powershell
uv pip install --python .venv\\Scripts\\python.exe -r requirements-dev.txt
.venv\\Scripts\\python.exe -m pytest -q
```

## Reproduction

The application and artifact-inspection notebook consume committed artifacts. They do not retrain models or recollect weather data. The separate training script and Colab notebook reproduce the experiment into `results/reproduction/` and `models/reproduction/`, preserving the committed evaluation and models.

- Dataset: `data/processed/rainfall_classification_v2.csv`
- Trained models: `models/*.pkl`
- Evaluation: `results/model_results.json`
- Figures: `results/figures/`
- Artifact notebook: `notebooks/rainfall_analysis_executed.ipynb`
- Audit: `docs/AUDIT_REPORT.md`
- Training guide: `docs/TRAINING_GUIDE.md`
- Academic report: `docs/ACADEMIC_REPORT.md`

## API

- `GET /api/health`
- `GET /api/dataset`
- `GET /api/evaluation`
- `GET /api/annual-trends`
- `GET /api/test-samples`
- `GET /api/models`
- `POST /api/predict`
- `POST /api/predict-test`
- `POST /api/experiment` — compare all four saved models on one held-out observation and inspect model-specific evidence

## Interface previews

![RainSense overview](assets/overview-desktop.png)

![RainSense atmospheric overview](assets/overview-motion-desktop.png)

![RainSense prediction studio](assets/predict-mobile.png)

![RainSense data explorer](assets/explore-mobile.png)

## Deployment

The [live Vercel deployment](https://rainsense-ai.vercel.app/) uses the repository's `vercel.json` Flask route configuration, Vercel-supported `.python-version` pin at Python 3.12, and lowercase `app` WSGI export in `app.py` (aliased to the existing `APP` instance for test and application compatibility). `requirements.txt` contains only the Flask and model runtime packages; notebook, plotting and test tools are in `requirements-dev.txt`. The committed model pipelines require scikit-learn `1.6.1`. The deployment was verified against the live health, model-list, dataset and prediction APIs after the entrypoint fix.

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

Primary data: [NOAA GHCN-Daily](https://www.ncei.noaa.gov/pub/data/ghcn/daily/) station `PK000041640`, DOI [10.7289/V5D21VHZ](https://doi.org/10.7289/V5D21VHZ). See the [academic report](docs/ACADEMIC_REPORT.md) for methodology, full validation evidence, held-out test results, references and limitations. This is a historical-weather research classifier, not a live operational forecast; annual precipitation sums reflect incomplete observation coverage.
