"""
Model Training Pipeline for RainSense AI
Trains 4 classifiers with chronological splits and proper evaluation
"""

import numpy as np
import json
import time
from pathlib import Path
from datetime import datetime, timedelta

# Check imports
try:
    from sklearn.tree import DecisionTreeClassifier
    from sklearn.naive_bayes import GaussianNB
    from sklearn.svm import SVC
    from sklearn.neural_network import MLPClassifier
    from sklearn.preprocessing import StandardScaler
    from sklearn.pipeline import Pipeline
    from sklearn.metrics import (
        accuracy_score, precision_score, recall_score, f1_score,
        confusion_matrix, classification_report
    )
    from sklearn.utils.class_weight import compute_sample_weight
    import joblib
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    print("⚠️  scikit-learn not available")
    print("   Please run the Colab notebook instead:")
    print("   notebooks/model_training_colab.ipynb")


class ModelTrainer:
    """Trains and evaluates rainfall prediction models"""
    
    def __init__(self, data_path="data/processed/rainfall_classification_v2.csv",
                 results_dir="results/reproduction", models_dir="models/reproduction"):
        self.data_path = Path(data_path)
        self.results_dir = Path(results_dir)
        self.models_dir = Path(models_dir)
        
        self.results_dir.mkdir(parents=True, exist_ok=True)
        self.models_dir.mkdir(parents=True, exist_ok=True)
        
        self.feature_cols = ['TMAX', 'TMIN', 'TEMP_RANGE', 'PRCP', 'SEASON_SIN', 'SEASON_COS']
        self.target_col = 'NEXT_DAY_RAIN'
    
    def load_data(self):
        """Load dataset"""
        print("Loading dataset...")
        
        data = []
        with open(self.data_path, 'r') as f:
            header = f.readline().strip().split(',')
            for line in f:
                values = line.strip().split(',')
                row = dict(zip(header, values))
                data.append(row)
        
        print(f"  Loaded {len(data)} samples")
        print(f"  Date range: {data[0]['date']} to {data[-1]['date']}")
        
        return data, header
    
    def prepare_features(self, data):
        """Extract features and target"""
        X = np.array([[float(row[col]) for col in self.feature_cols] for row in data])
        y = np.array([int(row[self.target_col]) for row in data])
        dates = np.array([row['date'] for row in data])
        
        rain_pct = 100 * y.mean()
        print(f"  Rain days: {y.sum()} ({rain_pct:.2f}%)")
        
        return X, y, dates
    
    def chronological_split(self, X, y, dates):
        """Create chronological 70/15/15 splits with boundary-target purging."""
        print("\nChronological split with next-day target boundary purging...")
        
        n = len(X)
        train_cut = int(0.70 * n)
        test_cut = int(0.85 * n)
        train_end = train_cut - 1
        val_start = train_cut
        val_end = test_cut - 1
        test_start = test_cut
        
        X_train = X[:train_end]
        y_train = y[:train_end]
        dates_train = dates[:train_end]
        
        X_val = X[val_start:val_end]
        y_val = y[val_start:val_end]
        dates_val = dates[val_start:val_end]
        
        X_test = X[test_start:]
        y_test = y[test_start:]
        dates_test = dates[test_start:]
        
        print(f"  Train: {len(X_train)} samples ({dates_train[0]} to {dates_train[-1]})")
        print(f"    Rain: {y_train.sum()} ({100*y_train.mean():.2f}%)")
        
        print(f"  Val:   {len(X_val)} samples ({dates_val[0]} to {dates_val[-1]})")
        print(f"    Rain: {y_val.sum()} ({100*y_val.mean():.2f}%)")
        
        print(f"  Test:  {len(X_test)} samples ({dates_test[0]} to {dates_test[-1]})")
        print(f"    Rain: {y_test.sum()} ({100*y_test.mean():.2f}%)")
        
        train_target_end = datetime.strptime(dates_train[-1], "%Y-%m-%d").date() + timedelta(days=1)
        val_target_end = datetime.strptime(dates_val[-1], "%Y-%m-%d").date() + timedelta(days=1)
        val_start_date = datetime.strptime(dates_val[0], "%Y-%m-%d").date()
        test_start_date = datetime.strptime(dates_test[0], "%Y-%m-%d").date()
        assert train_target_end < val_start_date, "A training target reaches the validation period!"
        assert val_target_end < test_start_date, "A validation target reaches the test period!"
        assert len(X_train) + len(X_val) + len(X_test) == n - 2
        print(f"  Purged boundary rows: {dates[train_end]} and {dates[val_end]}")
        print("  ✓ Next-day target dates remain before the following partition")
        
        return (X_train, y_train, dates_train,
                X_val, y_val, dates_val,
                X_test, y_test, dates_test)
    
    def evaluate_model(self, name, y_true, y_pred):
        """Calculate metrics"""
        return {
            'model': name,
            'accuracy': float(accuracy_score(y_true, y_pred)),
            'precision': float(precision_score(y_true, y_pred, zero_division=0)),
            'recall': float(recall_score(y_true, y_pred, zero_division=0)),
            'f1': float(f1_score(y_true, y_pred, zero_division=0)),
            'confusion_matrix': confusion_matrix(y_true, y_pred).tolist()
        }
    
    def train_baselines(self, X_val, y_val):
        """Train baseline models"""
        print("\n" + "=" * 70)
        print("BASELINES")
        print("=" * 70)
        
        # Baseline 1: Majority class
        y_pred_majority = np.zeros_like(y_val)
        baseline_majority = self.evaluate_model('Majority Class (No Rain)', y_val, y_pred_majority)
        
        print(f"\n1. Majority Class (No Rain):")
        print(f"   F1 (Rain): {baseline_majority['f1']:.4f}")
        
        # Baseline 2: Rainfall persistence
        current_rain = (X_val[:, 3] >= 0.1).astype(int)  # PRCP column
        baseline_persistence = self.evaluate_model('Rainfall Persistence', y_val, current_rain)
        
        print(f"\n2. Rainfall Persistence:")
        print(f"   F1 (Rain): {baseline_persistence['f1']:.4f}")
        
        return [baseline_majority, baseline_persistence]
    
    def train_decision_tree(self, X_train, y_train, X_val, y_val, X_test, y_test):
        """Train Decision Tree"""
        print("\n" + "=" * 70)
        print("DECISION TREE")
        print("=" * 70)
        
        start_time = time.time()
        
        clf = DecisionTreeClassifier(
            criterion='entropy',
            max_depth=10,
            min_samples_split=20,
            min_samples_leaf=10,
            class_weight='balanced',
            random_state=42
        )
        
        clf.fit(X_train, y_train)
        train_time = time.time() - start_time
        
        y_val_pred = clf.predict(X_val)
        y_test_pred = clf.predict(X_test)
        
        results = self.evaluate_model('Decision Tree', y_val, y_val_pred)
        results['train_time'] = train_time
        results['test_predictions'] = y_test_pred
        
        print(f"\nTrain time: {train_time:.2f}s")
        print(f"Val F1 (Rain): {results['f1']:.4f}")
        
        return clf, results, y_test_pred
    
    def train_gaussian_nb(self, X_train, y_train, X_val, y_val, X_test, y_test):
        """Train Gaussian Naive Bayes"""
        print("\n" + "=" * 70)
        print("GAUSSIAN NAIVE BAYES")
        print("=" * 70)
        
        start_time = time.time()
        
        # Use sample weights for class imbalance
        sample_weights = compute_sample_weight('balanced', y_train)
        
        clf = GaussianNB()
        clf.fit(X_train, y_train, sample_weight=sample_weights)
        train_time = time.time() - start_time
        
        y_val_pred = clf.predict(X_val)
        y_test_pred = clf.predict(X_test)
        
        results = self.evaluate_model('Gaussian Naive Bayes', y_val, y_val_pred)
        results['train_time'] = train_time
        results['test_predictions'] = y_test_pred
        
        print(f"\nTrain time: {train_time:.2f}s")
        print(f"Val F1 (Rain): {results['f1']:.4f}")
        
        return clf, results, y_test_pred
    
    def train_svm(self, X_train, y_train, X_val, y_val, X_test, y_test):
        """Train SVM"""
        print("\n" + "=" * 70)
        print("SUPPORT VECTOR MACHINE")
        print("=" * 70)
        
        start_time = time.time()
        
        pipeline = Pipeline([
            ('scaler', StandardScaler()),
            ('svm', SVC(
                kernel='rbf',
                C=1.0,
                gamma='scale',
                class_weight='balanced',
                random_state=42
            ))
        ])
        
        pipeline.fit(X_train, y_train)
        train_time = time.time() - start_time
        
        y_val_pred = pipeline.predict(X_val)
        y_test_pred = pipeline.predict(X_test)
        
        results = self.evaluate_model('Support Vector Machine', y_val, y_val_pred)
        results['train_time'] = train_time
        results['test_predictions'] = y_test_pred
        
        print(f"\nTrain time: {train_time:.2f}s")
        print(f"Val F1 (Rain): {results['f1']:.4f}")
        
        return pipeline, results, y_test_pred
    
    def train_mlp(self, X_train, y_train, X_val, y_val, X_test, y_test):
        """Train MLP"""
        print("\n" + "=" * 70)
        print("MULTI-LAYER PERCEPTRON (NEURAL NETWORK)")
        print("=" * 70)
        
        start_time = time.time()
        
        pipeline = Pipeline([
            ('scaler', StandardScaler()),
            ('mlp', MLPClassifier(
                hidden_layer_sizes=(64, 32),
                activation='relu',
                solver='adam',
                alpha=0.0001,
                learning_rate='adaptive',
                learning_rate_init=0.001,
                max_iter=500,
                early_stopping=True,
                validation_fraction=0.1,
                n_iter_no_change=20,
                random_state=42,
                verbose=False
            ))
        ])
        
        pipeline.fit(X_train, y_train)
        train_time = time.time() - start_time
        
        mlp_clf = pipeline.named_steps['mlp']
        n_iter = mlp_clf.n_iter_
        converged = n_iter < mlp_clf.max_iter
        
        y_val_pred = pipeline.predict(X_val)
        y_test_pred = pipeline.predict(X_test)
        
        results = self.evaluate_model('Multi-Layer Perceptron', y_val, y_val_pred)
        results['train_time'] = train_time
        results['n_iterations'] = int(n_iter)
        results['converged'] = bool(converged)
        results['test_predictions'] = y_test_pred
        
        print(f"\nTrain time: {train_time:.2f}s")
        print(f"Iterations: {n_iter} (converged: {converged})")
        print(f"Val F1 (Rain): {results['f1']:.4f}")
        
        return pipeline, results, y_test_pred
    
    def select_best_model(self, models_results):
        """Select best model by validation F1"""
        print("\n" + "=" * 70)
        print("MODEL COMPARISON")
        print("=" * 70)
        
        print(f"\n{'Model':<30} {'Val F1 (Rain)':>15} {'Train Time':>12}")
        print("-" * 70)
        
        for name, results in models_results.items():
            f1 = results['f1']
            train_time = results.get('train_time', 0)
            print(f"{results['model']:<30} {f1:>15.4f} {train_time:>11.2f}s")
        
        # Find best by F1
        best_name = max(models_results.keys(), key=lambda k: models_results[k]['f1'])
        best_results = models_results[best_name]
        
        print("=" * 70)
        print(f"\n✓ BEST MODEL: {best_results['model']}")
        print(f"  Validation F1 (Rain): {best_results['f1']:.4f}")
        
        return best_name, best_results
    
    def evaluate_test(self, model_name, y_test, y_test_pred):
        """Evaluate on test set"""
        print("\n" + "=" * 70)
        print(f"TEST SET EVALUATION - {model_name}")
        print("=" * 70)
        
        test_results = self.evaluate_model(model_name, y_test, y_test_pred)
        
        print(f"\nTest Performance:")
        print(f"  Accuracy:  {test_results['accuracy']:.4f}")
        print(f"  Precision: {test_results['precision']:.4f}")
        print(f"  Recall:    {test_results['recall']:.4f}")
        print(f"  F1 (Rain): {test_results['f1']:.4f}")
        print(f"\nConfusion Matrix:")
        print(f"  {test_results['confusion_matrix']}")
        print("  [[TN  FP]")
        print("   [FN  TP]]")
        
        return test_results
    
    def save_results(self, all_results):
        """Save results to JSON"""
        results_file = self.results_dir / "model_results.json"
        
        with open(results_file, 'w') as f:
            json.dump(all_results, f, indent=2)
        
        print(f"\n✓ Results saved to {results_file}")
    
    def save_models(self, models_dict, best_model_name):
        """Save trained models"""
        for name, model in models_dict.items():
            if model is not None:
                filename = name.lower().replace(' ', '_').replace('(', '').replace(')', '') + '.pkl'
                filepath = self.models_dir / filename
                joblib.dump(model, filepath)
                print(f"  Saved {filepath}")
        
        # Save best model
        best_model = models_dict[best_model_name]
        joblib.dump(best_model, self.models_dir / 'best_model.pkl')
        print(f"  Saved best_model.pkl ({best_model_name})")
    
    def run(self):
        """Execute complete training pipeline"""
        if not SKLEARN_AVAILABLE:
            print("\n❌ Cannot run - scikit-learn not installed")
            print("   Please use the Colab notebook instead")
            return False
        
        print("=" * 70)
        print("RAINSENSE AI - MODEL TRAINING")
        print("=" * 70)
        print(f"Timestamp: {datetime.now().isoformat()}")
        
        # Load and prepare data
        data, header = self.load_data()
        X, y, dates = self.prepare_features(data)
        
        # Split
        X_train, y_train, dates_train, X_val, y_val, dates_val, X_test, y_test, dates_test = \
            self.chronological_split(X, y, dates)
        
        # Baselines
        baselines = self.train_baselines(X_val, y_val)
        
        # Train models
        dt_model, dt_results, dt_test_pred = self.train_decision_tree(
            X_train, y_train, X_val, y_val, X_test, y_test)
        
        gnb_model, gnb_results, gnb_test_pred = self.train_gaussian_nb(
            X_train, y_train, X_val, y_val, X_test, y_test)
        
        svm_model, svm_results, svm_test_pred = self.train_svm(
            X_train, y_train, X_val, y_val, X_test, y_test)
        
        mlp_model, mlp_results, mlp_test_pred = self.train_mlp(
            X_train, y_train, X_val, y_val, X_test, y_test)
        
        # Select best
        models_results = {
            'decision_tree': dt_results,
            'gaussian_nb': gnb_results,
            'svm': svm_results,
            'mlp': mlp_results
        }
        
        best_name, best_val_results = self.select_best_model(models_results)
        
        # Test evaluation
        best_test_pred = models_results[best_name]['test_predictions']
        for result in models_results.values():
            result.pop('test_predictions')
        test_results = self.evaluate_test(best_val_results['model'], y_test, best_test_pred)
        
        # Compile results
        all_results = {
            'timestamp': datetime.now().isoformat(),
            'dataset': {
                'path': str(self.data_path),
                'total_samples': len(X),
                'experimental_samples': len(X_train) + len(X_val) + len(X_test),
                'purged_boundary_samples': len(X) - len(X_train) - len(X_val) - len(X_test),
                'train_samples': len(X_train),
                'val_samples': len(X_val),
                'test_samples': len(X_test),
                'features': self.feature_cols,
                'target': self.target_col
            },
            'baselines': baselines,
            'models': models_results,
            'best_model': {
                'name': best_val_results['model'],
                'selection_criterion': 'Validation Rain F1',
                'validation': best_val_results,
                'test': test_results
            }
        }
        
        # Save results
        self.save_results(all_results)
        
        # Save models
        print(f"\nSaving models to {self.models_dir}/")
        models_dict = {
            'decision_tree': dt_model,
            'gaussian_nb': gnb_model,
            'svm': svm_model,
            'mlp': mlp_model
        }
        self.save_models(models_dict, best_name)
        
        print("\n" + "=" * 70)
        print("TRAINING COMPLETE")
        print("=" * 70)
        print(f"\n✓ Best model: {best_val_results['model']}")
        print(f"  Validation F1: {best_val_results['f1']:.4f}")
        print(f"  Test F1: {test_results['f1']:.4f}")
        print("=" * 70)
        
        return True


if __name__ == "__main__":
    trainer = ModelTrainer()
    success = trainer.run()
    
    if not success:
        print("\nTo train models, either:")
        print("1. Install dependencies: pip install scikit-learn pandas numpy joblib")
        print("2. Use Google Colab notebook: notebooks/model_training_colab.ipynb")
