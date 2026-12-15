import json
from pathlib import Path

import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score

from app import APP, FEATURES, MODEL_ORDER, TEST_START, app
from src.train_models import ModelTrainer

ROOT = Path(__file__).resolve().parents[1]


def test_vercel_app_export_preserves_existing_app_reference():
    assert app is APP
    assert app.test_client().get("/api/health").status_code == 200


def test_data_gate_and_artifacts():
    data = pd.read_csv(ROOT / "data" / "processed" / "rainfall_classification_v2.csv")
    assert len(data) >= 1500
    assert data["NEXT_DAY_RAIN"].nunique() == 2
    assert data["date"].is_unique
    assert not data[FEATURES + ["NEXT_DAY_RAIN"]].isna().any().any()
    for model in [
        "best_model.pkl", "decision_tree.pkl", "gaussian_nb.pkl",
        "svm_pipeline.pkl", "mlp_pipeline.pkl",
    ]:
        assert (ROOT / "models" / model).exists()


def test_api_routes():
    client = APP.test_client()
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/dataset").status_code == 200
    assert client.get("/api/evaluation").status_code == 200
    assert isinstance(client.get("/api/annual-trends").get_json(), list)
    seasonal = client.get("/api/seasonal-patterns")
    assert seasonal.status_code == 200
    assert len(seasonal.get_json()) == 12
    assert client.get("/api/test-samples?limit=20").status_code == 200
    assert client.get("/").status_code == 200


def test_runtime_model_choices():
    client = APP.test_client()
    response = client.get("/api/models")
    assert response.status_code == 200
    available = response.get_json()["available"]
    assert tuple(available) == MODEL_ORDER


def test_real_manual_prediction_for_each_classifier():
    client = APP.test_client()
    for model in MODEL_ORDER:
        response = client.post(
            "/api/predict",
            json={
                "model": model,
                "TMAX": 32,
                "TMIN": 22,
                "TEMP_RANGE": 10,
                "PRCP": 0,
                "SEASON_SIN": 0,
                "SEASON_COS": 1,
            },
        )
        assert response.status_code == 200, (model, response.get_json())
        data = response.get_json()
        assert data["prediction"] in (0, 1)
        if model == "Support Vector Machine":
            assert data["rainfall_probability"] is None
            assert isinstance(data["decision_score"], float)
        else:
            assert 0 <= data["rainfall_probability"] <= 1


def test_real_heldout_prediction_for_each_classifier():
    client = APP.test_client()
    for model in MODEL_ORDER:
        response = client.post(
            "/api/predict-test",
            json={"model": model, "test_index": 0},
        )
        assert response.status_code == 200, (model, response.get_json())
        data = response.get_json()
        assert data["prediction"] in (0, 1)
        assert data["recorded_outcome"] in (0, 1)
        assert data["recorded_label"] in ("Rain", "No rain")
        assert data["date"]


def test_four_model_heldout_experiment_exposes_real_explanations():
    response = APP.test_client().post("/api/experiment", json={"test_index": 0})
    assert response.status_code == 200, response.get_json()
    result = response.get_json()
    assert [entry["model"] for entry in result["models"]] == list(MODEL_ORDER)
    assert result["recorded_outcome"] in (0, 1)
    explanations = {entry["model"]: entry["explanation"] for entry in result["models"]}
    assert explanations["Decision Tree"]["kind"] == "decision_path"
    assert explanations["Gaussian Naive Bayes"]["kind"] == "naive_bayes_evidence"
    assert explanations["Support Vector Machine"]["kind"] == "svm_margin"
    assert explanations["Multi-Layer Perceptron"]["architecture"] == [6, 64, 32, 1]


def test_experiment_rejects_out_of_range_test_index():
    response = APP.test_client().post("/api/experiment", json={"test_index": 578})
    assert response.status_code == 400


def test_purged_chronological_partitions_prevent_next_day_target_overlap():
    trainer = ModelTrainer()
    data, _ = trainer.load_data()
    X, y, dates = trainer.prepare_features(data)
    split = trainer.chronological_split(X, y, dates)
    X_train, _, train_dates, X_val, _, val_dates, X_test, _, test_dates = split
    assert (len(X_train), len(X_val), len(X_test)) == (2694, 576, 578)
    from datetime import date, timedelta

    assert date.fromisoformat(train_dates[-1]) + timedelta(days=1) < date.fromisoformat(val_dates[0])
    assert date.fromisoformat(val_dates[-1]) + timedelta(days=1) < date.fromisoformat(test_dates[0])
    assert TEST_START == 3272


def test_saved_best_model_reproduces_authoritative_heldout_metrics():
    data = pd.read_csv(ROOT / "data" / "processed" / "rainfall_classification_v2.csv")
    results = json.loads((ROOT / "results" / "model_results.json").read_text(encoding="utf-8"))
    heldout = data.iloc[TEST_START:]
    features = heldout[FEATURES].to_numpy()
    actual = heldout["NEXT_DAY_RAIN"].to_numpy()
    response = APP.test_client().post(
        "/api/predict-test",
        json={"model": "Gaussian Naive Bayes", "test_index": 0},
    )
    assert response.status_code == 200
    import joblib

    model = joblib.load(ROOT / "models" / "gaussian_nb.pkl")
    predicted = model.predict(features)
    test_metrics = results["best_model"]["test"]
    assert confusion_matrix(actual, predicted).tolist() == test_metrics["test_confusion_matrix"]
    assert accuracy_score(actual, predicted) == test_metrics["test_accuracy"]
    assert precision_score(actual, predicted) == test_metrics["test_precision"]
    assert recall_score(actual, predicted) == test_metrics["test_recall"]
    assert f1_score(actual, predicted) == test_metrics["test_f1"]


def test_all_saved_validation_metrics_match_authoritative_results():
    import joblib

    data = pd.read_csv(ROOT / "data" / "processed" / "rainfall_classification_v2.csv")
    results = json.loads((ROOT / "results" / "model_results.json").read_text(encoding="utf-8"))
    validation = data.iloc[2695:3271]
    actual = validation["NEXT_DAY_RAIN"].to_numpy()
    model_files = {
        "decision_tree": "decision_tree.pkl",
        "gaussian_nb": "gaussian_nb.pkl",
        "svm": "svm_pipeline.pkl",
        "mlp": "mlp_pipeline.pkl",
    }
    for key, filename in model_files.items():
        model = joblib.load(ROOT / "models" / filename)
        predicted = model.predict(validation[FEATURES].to_numpy())
        recorded = results["models"][key]
        assert confusion_matrix(actual, predicted).tolist() == recorded["val_confusion_matrix"]
        assert accuracy_score(actual, predicted) == recorded["val_accuracy"]
        assert precision_score(actual, predicted) == recorded["val_precision"]
        assert recall_score(actual, predicted) == recorded["val_recall"]
        assert f1_score(actual, predicted) == recorded["val_f1"]


def test_dataset_api_explains_funnel_exclusions():
    response = APP.test_client().get("/api/dataset")
    assert response.status_code == 200
    funnel = response.get_json()["funnel"]
    assert funnel == {
        "unique_observation_dates": 16299,
        "complete_daily_observations": 6244,
        "eligible_classification_samples": 3850,
        "experimental_samples": 3848,
        "excluded_for_incomplete_observations": 10055,
        "excluded_without_next_day_target": 2394,
        "purged_at_partition_boundaries": 2,
    }


def test_invalid_prediction_inputs():
    client = APP.test_client()
    missing = client.post("/api/predict", json={"model": "SVM"})
    assert missing.status_code == 400
    invalid = client.post(
        "/api/predict",
        json={
            "model": "Gaussian Naive Bayes",
            "TMAX": 32, "TMIN": 22, "TEMP_RANGE": 10,
            "PRCP": 500, "SEASON_SIN": 0, "SEASON_COS": 1,
        },
    )
    assert invalid.status_code == 400
    inconsistent_range = client.post(
        "/api/predict",
        json={
            "model": "Gaussian Naive Bayes",
            "TMAX": 32, "TMIN": 22, "TEMP_RANGE": 8,
            "PRCP": 0, "SEASON_SIN": 0, "SEASON_COS": 1,
        },
    )
    assert inconsistent_range.status_code == 400


def test_executed_notebook_does_not_retrain():
    notebook = json.loads(
        (ROOT / "notebooks" / "rainfall_analysis_executed.ipynb").read_text(encoding="utf-8")
    )
    sources = "\n".join(
        "".join(cell.get("source", []))
        for cell in notebook["cells"]
        if cell["cell_type"] == "code"
    )
    assert ".fit(" not in sources
    assert "retrain" not in sources.lower()


def test_corrected_partitions_and_authoritative_metrics():
    results = json.loads((ROOT / "results" / "model_results.json").read_text())
    assert results["dataset"]["train_samples"] == 2694
    assert results["dataset"]["val_samples"] == 576
    assert results["dataset"]["test_samples"] == 578
    assert results["best_model"]["name"] == "Gaussian Naive Bayes"
    assert results["best_model"]["test"]["test_f1"] == 0.33986928104575165


def test_training_notebook_has_one_split_block():
    notebook = json.loads(
        (ROOT / "notebooks" / "model_training_colab.ipynb").read_text(encoding="utf-8")
    )
    sources = "\n".join(
        "".join(cell.get("source", []))
        for cell in notebook["cells"]
        if cell["cell_type"] == "code"
    )
    assert sources.count("train_cut = int(0.70 * n)") == 1
    assert sources.count("test_cut = int(0.85 * n)") == 1
