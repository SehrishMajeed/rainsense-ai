import json
import math
from pathlib import Path

import joblib
import pandas as pd
from flask import Flask, jsonify, render_template, request

ROOT = Path(__file__).resolve().parent
APP = Flask(__name__)

FEATURES = ["TMAX", "TMIN", "TEMP_RANGE", "PRCP", "SEASON_SIN", "SEASON_COS"]
MODEL_FILES = {
    "Decision Tree": "decision_tree.pkl",
    "Gaussian Naive Bayes": "gaussian_nb.pkl",
    "Support Vector Machine": "svm_pipeline.pkl",
    "Multi-Layer Perceptron": "mlp_pipeline.pkl",
}


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_dataset():
    return pd.read_csv(
        ROOT / "data" / "processed" / "rainfall_classification_v2.csv",
        parse_dates=["date"],
    )


@APP.get("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "system": "RainSense AI historical rainfall classifier",
    })


@APP.get("/api/dataset")
def dataset():
    data = load_dataset()
    provenance = load_json(ROOT / "data" / "raw" / "provenance.json")
    return jsonify({
        "provenance": provenance,
        "samples": len(data),
        "date_start": data["date"].min().strftime("%Y-%m-%d"),
        "date_end": data["date"].max().strftime("%Y-%m-%d"),
        "class_distribution": {
            "no_rain": int((data["NEXT_DAY_RAIN"] == 0).sum()),
            "rain": int((data["NEXT_DAY_RAIN"] == 1).sum()),
        },
        "missing_values": int(data[FEATURES + ["NEXT_DAY_RAIN"]].isna().sum().sum()),
        "features": FEATURES,
        "target": "NEXT_DAY_RAIN",
    })


@APP.get("/api/evaluation")
def evaluation():
    return jsonify(load_json(ROOT / "results" / "model_results.json"))


@APP.get("/api/annual-trends")
def annual_trends():
    data = load_dataset()
    trends = (
        data.assign(year=data["date"].dt.year)
        .groupby("year")
        .agg(
            observations=("NEXT_DAY_RAIN", "size"),
            rain_days=("NEXT_DAY_RAIN", "sum"),
            precipitation_mm=("PRCP", "sum"),
            mean_temperature_c=("TMAX", "mean"),
        )
        .reset_index()
    )
    trends["rain_rate"] = trends["rain_days"] / trends["observations"]
    return jsonify(trends.round(4).to_dict(orient="records"))


@APP.get("/api/test-samples")
def test_samples():
    data = load_dataset()
    test_start = int(len(data) * 0.85)
    limit = min(max(int(request.args.get("limit", 578)), 1), 578)
    offset = min(max(int(request.args.get("offset", 0)), 0), 577)
    test = data.iloc[test_start:].iloc[offset:offset + limit]
    records = test.to_dict(orient="records")
    for record in records:
        record["date"] = pd.Timestamp(record["date"]).strftime("%Y-%m-%d")
        record["test_index"] = int(record.pop("__test_index")) if "__test_index" in record else None
    for local_index, record in enumerate(records):
        record["test_index"] = offset + local_index
    return jsonify(records)


@APP.get("/api/models")
def models():
    results = load_json(ROOT / "results" / "model_results.json")
    return jsonify({
        "available": [
            "Gaussian Naive Bayes",
            "Support Vector Machine",
            "Multi-Layer Perceptron",
        ],
        "selected": results["best_model"]["name"],
        "features": FEATURES,
        "partition_sizes": results["dataset"],
    })


def validate_payload(payload):
    missing = [name for name in FEATURES if name not in payload]
    if missing:
        return None, {"error": "Missing features", "missing": missing}
    values = []
    for name in FEATURES:
        try:
            value = float(payload[name])
        except (TypeError, ValueError):
            return None, {"error": "All features must be numeric", "invalid": name}
        if not math.isfinite(value) or value < -100 or value > 500:
            return None, {"error": "Feature value is outside the accepted range", "invalid": name}
        values.append(value)
    if not -10 <= values[0] <= 50 or not -10 <= values[1] <= 50:
        return None, {"error": "Temperature values must be between -10 and 50 C", "invalid": "TMAX/TMIN"}
    if values[2] < 0 or values[2] > 60:
        return None, {"error": "Temperature range must be between 0 and 60 C", "invalid": "TEMP_RANGE"}
    if values[3] < 0 or values[3] > 307.1:
        return None, {"error": "Precipitation must be between 0 and 307.1 mm", "invalid": "PRCP"}
    if abs(values[4]) > 1 or abs(values[5]) > 1:
        return None, {"error": "Seasonal encodings must be between -1 and 1", "invalid": "SEASON_SIN/SEASON_COS"}
    return values, None


@APP.post("/api/predict")
def predict():
    payload = request.get_json(silent=True) or {}
    model_name = payload.get("model", "Gaussian Naive Bayes")
    if model_name not in MODEL_FILES:
        return jsonify({"error": "Unknown model"}), 400
    values, error = validate_payload(payload)
    if error:
        return jsonify(error), 400
    try:
        model = joblib.load(ROOT / "models" / MODEL_FILES[model_name])
    except (OSError, TypeError, ValueError) as error:
        return jsonify({
            "error": "This trained model is unavailable in the current runtime.",
            "detail": str(error),
        }), 503
    frame = pd.DataFrame([values], columns=FEATURES).to_numpy()
    prediction = int(model.predict(frame)[0])
    probability = float(model.predict_proba(frame)[0][1])
    return jsonify({
        "model": model_name,
        "prediction": prediction,
        "rainfall_probability": probability,
        "label": "Rain" if prediction == 1 else "No rain",
        "context": "Academic historical-weather classifier; not an operational forecast",
    })


@APP.post("/api/predict-test")
def predict_test():
    payload = request.get_json(silent=True) or {}
    model_name = payload.get("model", "Gaussian Naive Bayes")
    try:
        test_index = int(payload["test_index"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "A valid test index is required"}), 400
    data = load_dataset()
    test_start = int(len(data) * 0.85)
    if test_index < 0 or test_index >= len(data) - test_start:
        return jsonify({"error": "Test index is outside the held-out partition"}), 400
    sample = data.iloc[test_start + test_index]
    if model_name not in MODEL_FILES:
        return jsonify({"error": "Unknown model"}), 400
    try:
        model = joblib.load(ROOT / "models" / MODEL_FILES[model_name])
    except (OSError, TypeError, ValueError) as error:
        return jsonify({
            "error": "This trained model is unavailable in the current runtime.",
            "detail": str(error),
        }), 503
    frame = pd.DataFrame([[sample[name] for name in FEATURES]], columns=FEATURES).to_numpy()
    prediction = int(model.predict(frame)[0])
    probability = float(model.predict_proba(frame)[0][1])
    outcome = int(sample["NEXT_DAY_RAIN"])
    return jsonify({
        "model": model_name,
        "date": sample["date"].strftime("%Y-%m-%d"),
        "prediction": prediction,
        "label": "Rain" if prediction == 1 else "No rain",
        "rainfall_probability": probability,
        "recorded_outcome": outcome,
        "recorded_label": "Rain" if outcome == 1 else "No rain",
        "context": "Academic historical-weather classifier; not an operational forecast",
    })


@APP.get("/")
def index():
    return render_template("index.html")


if __name__ == "__main__":
    APP.run(host="127.0.0.1", port=5000, debug=False)
