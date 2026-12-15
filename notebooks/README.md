# RainSense AI - Training Notebooks

## Model Training Colab Notebook

**File**: `model_training_colab.ipynb`

### Purpose

Trains all 4 required classifiers for next-day rainfall prediction using the verified NOAA dataset.

### Features

- ✅ Chronological 70/15/15 train/validation/test splits
- ✅ Leakage-free preprocessing
- ✅ Class imbalance handling
- ✅ Majority and persistence baselines
- ✅ Complete evaluation metrics
- ✅ Model selection by validation rainfall F1
- ✅ Saved trained models

### Models Trained

1. **Decision Tree Classifier** - Entropy criterion with regularization
2. **Gaussian Naive Bayes** - With balanced sample weights
3. **Support Vector Machine** - RBF kernel with standardization
4. **Multi-Layer Perceptron** - 2 hidden layers (64, 32 neurons)

### How to Use

#### Option 1: Google Colab (Recommended)

1. Go to [Google Colab](https://colab.research.google.com/)
2. Click **File → Upload notebook**
3. Upload `model_training_colab.ipynb`
4. Run all cells in order

The notebook will:
- Clone the repository automatically
- Load the verified dataset
- Train all models
- Display results
- Save models (can be downloaded from Colab)

#### Option 2: Local Jupyter

**Requirements**:
```bash
pip install jupyter numpy pandas scikit-learn joblib
```

**Run**:
```bash
cd notebooks
jupyter notebook model_training_colab.ipynb
```

### Dataset

**Input**: `../data/processed/rainfall_classification_v2.csv`

- 3,850 verified samples
- 6 features: TMAX, TMIN, TEMP_RANGE, PRCP, SEASON_SIN, SEASON_COS
- Target: NEXT_DAY_RAIN (binary)
- Date range: 1957-2026 (69.4 years)

### Output

**Results**: `../results/model_results.json`

Contains:
- Dataset statistics
- Baseline performance
- All 4 model results (accuracy, precision, recall, F1, confusion matrix)
- Best model selection
- Test set evaluation

**Models**: `../models/`
- `decision_tree.pkl`
- `gaussian_nb.pkl`
- `svm_pipeline.pkl`
- `mlp_pipeline.pkl`
- `best_model.pkl` (selected best performer)

### Evaluation Metrics

For each model:
- **Accuracy** - Overall correctness
- **Precision** - Rain prediction reliability
- **Recall** - Rain detection rate
- **F1 Score** - Harmonic mean (rain class)
- **Confusion Matrix** - [[TN, FP], [FN, TP]]

**Selection criterion**: Validation rainfall F1 score (highest)

### Temporal Integrity

✅ **Chronological splits** - No random shuffling
✅ **No leakage** - Train dates < Validation dates < Test dates
✅ **Features** - Current day only (no future information)
✅ **Target** - Next-calendar-day precipitation only

### Class Imbalance

Rain days: ~8% (minority class)

Addressed through:
- `class_weight='balanced'` for Decision Tree and SVM
- Sample weights for Gaussian NB
- Balanced metrics (precision, recall, F1)

### Baselines

1. **Majority Class** - Always predict no rain
2. **Rainfall Persistence** - Predict same as today

All ML models must outperform baselines on validation rainfall F1.

### Expected Runtime

**On Google Colab (Free tier)**:
- Decision Tree: ~1-2 seconds
- Gaussian NB: ~0.5 seconds
- SVM: ~10-20 seconds
- MLP: ~30-60 seconds
- **Total**: ~1-2 minutes

### Troubleshooting

**Issue**: "Module not found"
**Solution**: The notebook auto-installs dependencies on Colab

**Issue**: "Dataset not found"
**Solution**: The notebook auto-clones the repository on Colab. For local use, ensure correct path.

**Issue**: "Memory error"
**Solution**: The dataset is small (3,850 samples). This should not occur. Restart runtime.

### Next Steps

After training:
1. Review results in `model_results.json`
2. Download trained models from `models/` directory
3. Use `best_model.pkl` for predictions
4. Document findings in academic report
5. Create visualizations for dashboard

### Academic Integrity

All models are trained from scratch on authentic NOAA data. No pretrained models are used. All results are actual experimental outcomes, not fabricated values.

### References

- NOAA GHCN-Daily: https://www.ncei.noaa.gov/pub/data/ghcn/daily/
- Scikit-learn: https://scikit-learn.org/
- Dataset DOI: 10.7289/V5D21VHZ
