import json
from pathlib import Path

import pandas as pd

from app import APP, FEATURES

ROOT = Path(__file__).resolve().parents[1]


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
    assert client.get("/api/annual-trends").status_code == 200
    assert client.get("/api/test-samples?limit=20").status_code == 200
    assert client.get("/").status_code == 200


def test_runtime_model_choices():
    client = APP.test_client()
    response = client.get("/api/models")
    assert response.status_code == 200
    available = response.get_json()["available"]
    assert "Gaussian Naive Bayes" in available
    assert "Decision Tree" not in available


def test_real_manual_prediction():
    client = APP.test_client()
    payload = {
        "model": "Gaussian Naive Bayes",
        "TMAX": 32,
        "TMIN": 22,
        "TEMP_RANGE": 10,
        "PRCP": 0,
        "SEASON_SIN": 0,
        "SEASON_COS": 1,
    }
    response = client.post("/api/predict", json=payload)
    assert response.status_code == 200
    data = response.get_json()
    assert data["prediction"] in (0, 1)
    assert 0 <= data["rainfall_probability"] <= 1


def test_real_heldout_prediction():
    client = APP.test_client()
    response = client.post(
        "/api/predict-test",
        json={"model": "Gaussian Naive Bayes", "test_index": 0},
    )
    assert response.status_code == 200
    data = response.get_json()
    assert data["recorded_outcome"] in (0, 1)
    assert data["recorded_label"] in ("Rain", "No rain")
    assert data["date"]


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
    assert sources.count("train_end = int(0.70 * n)") == 1
