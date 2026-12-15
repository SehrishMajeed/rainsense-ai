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

### Method 1: Google Colab (Recommended)

**Why**: No local installation needed, free GPU/CPU, pre-installed dependencies

**Steps**:
1. Go to [https://colab.research.google.com/](https://colab.research.google.com/)
2. Upload `notebooks/model_training_colab.ipynb`
3. Run all cells (Runtime → Run all)
4. Wait ~1-2 minutes for completion
5. Download results from Files panel:
   - `results/model_results.json`
   - `models/*.pkl` (trained models)

**Colab automatically**:
- Clones the repository
- Loads the dataset
- Trains all 4 models
- Evaluates and selects best model
- Saves results and models

### Method 2: Local Python Script

**Requirements**:
```bash
pip install scikit-learn pandas numpy joblib
```

**Run**:
```bash
cd rainsense-ai
python src/train_models.py
```

**Output**:
- `results/model_results.json` - All metrics
- `models/*.pkl` - Trained model files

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
- Architecture: 6 → 64 → 32 → 2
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

### 2. Chronological Split (70/15/15)

**Critical**: Weather data must NOT be randomly shuffled

```
Train:      2,695 samples (1957-2001)
Validation:   577 samples (2001-2017)
Test:         578 samples (2017-2026)
```

**Verification**:
- Train dates < Validation dates < Test dates
- No temporal overlap
- No future information leakage

### 3. Baseline Models

#### Baseline 1: Majority Class
- **Strategy**: Always predict "no rain"
- **Purpose**: Minimum acceptable performance
- **Expected F1**: ~0.00 (predicts no rain, misses all rain)

#### Baseline 2: Rainfall Persistence
- **Strategy**: If raining today, predict rain tomorrow
- **Purpose**: Naive temporal baseline
- **Expected F1**: 0.05-0.15 (some correlation exists)

**All ML models must outperform both baselines**

### 4. Model Training

Each model trained on training set (2,695 samples) with:
- Class imbalance handling
- Proper preprocessing (scaling for SVM/MLP)
- Validation monitoring (MLP early stopping)

### 5. Model Selection

**Selection criterion**: Validation Rainfall F1 (highest)

**Why F1**:
- Balances precision and recall
- Critical for imbalanced classes (8% rain)
- Rain class is the positive class (more important)

**Not accuracy**: 92% accuracy achieved by always predicting "no rain"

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

## Expected Results Range

Based on similar rainfall prediction studies:

| Metric | Baseline | Expected ML Range | Good Performance |
|--------|----------|-------------------|------------------|
| Accuracy | 0.92 | 0.70-0.90 | > 0.80 |
| Precision (Rain) | 0.00-0.10 | 0.10-0.40 | > 0.25 |
| Recall (Rain) | 0.00-0.20 | 0.20-0.60 | > 0.40 |
| F1 (Rain) | 0.00-0.15 | 0.15-0.45 | > 0.30 |

**Note**: Rainfall prediction is inherently difficult (chaotic system)
Modest improvements over baseline are scientifically valuable

## Output Files

### results/model_results.json

```json
{
  "timestamp": "2026-12-15T...",
  "dataset": {
    "total_samples": 3850,
    "train_samples": 2695,
    "val_samples": 577,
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

- `decision_tree.pkl` - Trained Decision Tree
- `gaussian_nb.pkl` - Trained Gaussian NB
- `svm_pipeline.pkl` - SVM with StandardScaler
- `mlp_pipeline.pkl` - MLP with StandardScaler
- `best_model.pkl` - Selected best performer

**Loading a model**:
```python
import joblib
model = joblib.load('models/best_model.pkl')
prediction = model.predict([[tmax, tmin, temp_range, prcp, season_sin, season_cos]])
```

## Troubleshooting

### "Module not found: sklearn"

**On local machine**:
```bash
pip install scikit-learn pandas numpy joblib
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

**Expected**: Rain prediction is difficult (8% base rate)
**Acceptable**: Any F1 > 0.15 beats baseline
**Good**: F1 > 0.30 is strong performance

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
