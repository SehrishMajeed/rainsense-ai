# Model Training Guide - RainSense AI

## Overview

This guide explains how to train the 4 required classifiers for next-day rainfall prediction using the verified NOAA dataset.

## Prerequisites

**Dataset**: 3,850 verified samples (already prepared)
- File: `data/processed/rainfall_classification_v2.csv`
- Features: 6 (TMAX, TMIN, TEMP_RANGE, PRCP, SEASON_SIN, SEASON_COS)
- Target: NEXT_DAY_RAIN (binary classification)
- Verified: No temporal leakage, proper units, correct labels

## Training Methods

The committed models and `results/model_results.json` are authoritative release artifacts. Reproduction does not overwrite these files: the script and notebook write new artifacts under `models/reproduction/` and `results/reproduction/`.

### Method 1: Google Colab (Recommended)

**Why**: No local installation needed, free GPU/CPU, pre-installed dependencies

**Steps**:
1. Open `notebooks/model_training_colab.ipynb`
2. Run the cells to reproduce the experiment
3. Find the new artifacts in `results/reproduction/` and `models/reproduction/`

**Colab automatically**:
- Clones the repository
- Loads the dataset
- Trains all 4 models
- Evaluates and selects best model
- Saves results and models

### Method 2: Local Python Script

**Requirements**:
Install the pinned environment from the repository root with Python 3.12.10:
```powershell
uv python install 3.12.10
uv venv --python 3.12.10 .venv
uv pip install --python .venv\Scripts\python.exe -r requirements-dev.txt
```

**Run**:
```powershell
.venv\Scripts\python.exe src\train_models.py
```

**Output**:
- `results/reproduction/model_results.json` - Reproduced metrics
- `models/reproduction/*.pkl` - Reproduced model files

## Models Trained

### 1. Decision Tree Classifier

**Configuration**:
- Criterion: Entropy (information gain)
- Max depth: 10 (prevent overfitting)
- Min samples split: 20
- Min samples leaf: 10
- Class weight: Balanced (address 8% rain imbalance)

**When it performs well**:
- Clear decision boundaries
- Non-linear relationships
- Interpretable rules needed

### 2. Gaussian Naive Bayes

**Configuration**:
- Assumption: Features follow Gaussian distribution
- Sample weights: Balanced (address imbalance)
- Output: Class estimates are not calibrated operational probabilities

**When it performs well**:
- Features relatively independent
- Fast training needed
- Probabilistic predictions desired

### 3. Support Vector Machine (SVM)

**Configuration**:
- Kernel: RBF (radial basis function)
- C: 1.0 (regularization)
- Gamma: Scale (kernel coefficient)
- Class weight: Balanced
- Preprocessing: StandardScaler (required for SVM)

**When it performs well**:
- Complex decision boundaries
- Good separation possible
- Standardized features

### 4. Multi-Layer Perceptron (Neural Network)

**Configuration**:
- Architecture: 6 → 64 → 32 → 1 binary output unit (two classes)
- Hidden layers: 2 (64, 32 neurons)
- Activation: ReLU
- Optimizer: Adam
- Learning rate: Adaptive (starts at 0.001)
- Max iterations: 500
- Early stopping: Yes (monitors validation)
- Preprocessing: StandardScaler

**When it performs well**:
- Complex non-linear patterns
- Sufficient training data
- Proper regularization

## Training Pipeline

### 1. Data Loading
```python
# Load 3,850 verified samples
df = pd.read_csv('data/processed/rainfall_classification_v2.csv')

# Features: 6 current-day features
# Target: NEXT_DAY_RAIN (0 or 1)
```

### 2. Chronological Split and Boundary Purging

**Critical**: Weather data must NOT be randomly shuffled

```
Train:      2,694 samples (1957-07-01 to 2010-06-11)
Validation:   576 samples (2010-06-17 to 2013-01-14)
Test:         578 samples (2013-01-16 to 2026-12-06)
```

The nominal 70% and 85% cut points each fall after an observation whose target is the next partition's first observation date. Those two rows are purged; the final sample counts are 2,694 / 576 / 578 (3,848 total). The split code checks the next-calendar-day target end against the following partition's first date.

**Verification**:
- Train dates < Validation dates < Test dates
- No temporal overlap
- No future information leakage

### 3. Baseline Models

#### Baseline 1: Majority Class
- **Strategy**: Always predict "no rain"
- **Purpose**: Minimum acceptable performance
- **Validation rain F1**: 0.0000

#### Baseline 2: Rainfall Persistence
- **Strategy**: If raining today, predict rain tomorrow
- **Purpose**: Naive temporal baseline
- **Validation rain F1**: 0.3262

The saved validation results are compared with both baselines. Not every classifier beats every baseline on every metric.

### 4. Model Training

Each model is trained on the training partition (2,694 samples) with:
- Class imbalance handling
- Proper preprocessing (scaling for SVM/MLP)
- MLP early stopping uses an internal holdout from training; the separate validation partition remains reserved for model selection

### 5. Model Selection

**Selection criterion**: Validation Rainfall F1 (highest)

**Why F1**:
- Balances precision and recall
- Critical for imbalanced classes (8% rain)
- Rain class is the positive class (more important)

**Not accuracy**: the validation majority-class baseline reaches 89.24% accuracy while detecting no rain events.

### 6. Test Evaluation

**Only the selected best model** evaluated on test set (578 samples)

Test set remains completely untouched during:
- Model selection
- Hyperparameter tuning
- Feature selection

## Evaluation Metrics

### For Each Model

#### Accuracy
```
Accuracy = (TP + TN) / (TP + TN + FP + FN)
```
Percentage of correct predictions (all classes)

#### Precision (Rain class)
```
Precision = TP / (TP + FP)
```
When model predicts rain, how often is it correct?

#### Recall (Rain class)
```
Recall = TP / (TP + FN)
```
Of all actual rain days, how many did model catch?

#### F1 Score (Rain class)
```
F1 = 2 × (Precision × Recall) / (Precision + Recall)
```
Harmonic mean - balances precision and recall

#### Confusion Matrix
```
[[TN  FP]   TN: Correctly predicted no rain
 [FN  TP]]  TP: Correctly predicted rain
            FP: False alarm (predicted rain, was dry)
            FN: Missed rain (predicted dry, was rain)
```

### Class Imbalance Context

Rain days: ~8% (302/3,850)
No-rain days: ~92% (3,548/3,850)

**Implications**:
- Accuracy misleading (92% by always predicting no-rain)
- Precision/Recall/F1 more informative
- Must use balanced class weights
- Focus on rain class performance

## Actual Results

Use the authoritative values in `results/model_results.json` and the complete comparison in `docs/ACADEMIC_REPORT.md`. The selected model's test metrics are accuracy 0.8253, precision 0.2826, recall 0.4262 and F1 0.3399. Do not substitute expected ranges for measured results.

## Output Files

### results/reproduction/model_results.json

```json
{
  "timestamp": "generated when the reproduction run is executed",
  "dataset": {
    "total_samples": 3850,
    "train_samples": 2694,
    "val_samples": 576,
    "test_samples": 578
  },
  "baselines": [...],
  "models": {
    "decision_tree": {...},
    "gaussian_nb": {...},
    "svm": {...},
    "mlp": {...}
  },
  "best_model": {
    "name": "...",
    "validation": {...},
    "test": {...}
  }
}
```

### models/ directory

- `models/reproduction/decision_tree.pkl` - Reproduced Decision Tree
- `models/reproduction/gaussian_nb.pkl` - Reproduced Gaussian NB
- `models/reproduction/svm_pipeline.pkl` - Reproduced SVM with StandardScaler
- `models/reproduction/mlp_pipeline.pkl` - Reproduced MLP with StandardScaler
- `models/reproduction/best_model.pkl` - Selected reproduction model

**Loading a model**:
```python
import joblib
model = joblib.load('models/reproduction/best_model.pkl')
prediction = model.predict([[tmax, tmin, temp_range, prcp, season_sin, season_cos]])
```

## Troubleshooting

### "Module not found: sklearn"

**On local machine**:
```powershell
uv python install 3.12.10
uv venv --python 3.12.10 .venv
uv pip install --python .venv\Scripts\python.exe -r requirements-dev.txt
```

**On Colab**: Already installed, restart runtime if needed

### "File not found: dataset"

**On Colab**: Notebook auto-clones repository

**On local**: Verify you're in the `rainsense-ai` directory

### "MLP did not converge"

**Normal**: 500 iterations may be insufficient
**Solution**: Early stopping activates (uses best validation score)
**Impact**: Minimal - model still usable

### Low F1 scores

Compare with the committed validation and test metrics; do not treat an unmeasured threshold as an expected result.

## Next Steps After Training

1. **Review `model_results.json`**
   - Compare all 4 models
   - Verify best model selection
   - Check test vs validation consistency

2. **Document Results**
   - Add actual metrics to `docs/report.md`
   - Update `README.md` with findings
   - Prepare confusion matrices for dashboard

3. **Model Selection Justification**
   - Explain why selected model performs best
   - Compare to baselines
   - Discuss limitations

4. **Deploy Best Model**
   - Load `best_model.pkl` in Flask API
   - Create prediction endpoint
   - Build dashboard interface

5. **Academic Report**
   - Include actual experimental results
   - Confusion matrices
   - Model comparison table
   - Discussion of class imbalance

## Academic Integrity

✅ **All models trained from scratch**
- No pretrained models used
- No downloaded classifiers
- Independent training on NOAA data

✅ **All results are actual experimental outcomes**
- No fabricated metrics
- No invented results
- Genuine convergence behavior

✅ **Proper citations**
- NOAA dataset (DOI: 10.7289/V5D21VHZ)
- Scikit-learn library
- Methodology papers

## References

- Menne et al. (2012), "An Overview of the Global Historical Climatology Network-Daily Database", DOI: 10.1175/JTECH-D-11-00103.1
- Scikit-learn: Machine Learning in Python, Pedregosa et al., JMLR 12, pp. 2825-2830, 2011
- NOAA GHCN-Daily: https://www.ncei.noaa.gov/pub/data/ghcn/daily/

## Support

**Issues running notebook**: Check notebooks/README.md
**Questions about metrics**: See this guide
**Data questions**: See docs/AUDIT_REPORT.md
**General questions**: See README.md
