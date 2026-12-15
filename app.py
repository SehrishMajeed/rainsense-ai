import json
import math
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from flask import Flask, jsonify, render_template, request

ROOT = Path(__file__).resolve().parent
APP = Flask(__name__)
app = APP

FEATURES = ["TMAX", "TMIN", "TEMP_RANGE", "PRCP", "SEASON_SIN", "SEASON_COS"]
MODEL_FILES = {
    "Decision Tree": "decision_tree.pkl",
    "Gaussian Naive Bayes": "gaussian_nb.pkl",
    "Support Vector Machine": "svm_pipeline.pkl",
    "Multi-Layer Perceptron": "mlp_pipeline.pkl",
}
MODEL_ORDER = tuple(MODEL_FILES)
TEST_START = 3272


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_dataset():
    return pd.read_csv(
        ROOT / "data" / "processed" / "rainfall_classification_v2.csv",
        parse_dates=["date"],
    )


def load_model(name):
    return joblib.load(ROOT / "models" / MODEL_FILES[name])


def inference_result(model, frame):
    prediction = int(model.predict(frame)[0])
    probability = None
    decision_score = None

    if hasattr(model, "predict_proba"):
        classes = list(model.classes_)
        probability = float(model.predict_proba(frame)[0][classes.index(1)])
    if hasattr(model, "decision_function"):
        decision_score = float(np.asarray(model.decision_function(frame)).reshape(-1)[0])

    return {
        "prediction": prediction,
        "label": "Rain" if prediction == 1 else "No rain",
        "rainfall_probability": probability,
        "decision_score": decision_score,
    }


def explain_prediction(name, model, frame):
    feature_values = frame[0].tolist()
    if name == "Decision Tree":
        node_ids = model.decision_path(frame).indices.tolist()
        tree = model.tree_
        path = []
        for node_id in node_ids:
            feature_index = int(tree.feature[node_id])
            if feature_index < 0:
                continue
            value = float(feature_values[feature_index])
            threshold = float(tree.threshold[node_id])
            path.append({
                "feature": FEATURES[feature_index],
                "value": value,
                "threshold": threshold,
                "branch": "<=" if value <= threshold else ">",
            })
        return {"kind": "decision_path", "steps": path}

    if name == "Gaussian Naive Bayes":
        classes = list(model.classes_)
        dry_index, rain_index = classes.index(0), classes.index(1)
        prior_delta = math.log(model.class_prior_[rain_index]) - math.log(model.class_prior_[dry_index])
        evidence = []
        for index, feature in enumerate(FEATURES):
            value = feature_values[index]
            rain_variance = max(float(model.var_[rain_index][index]), np.finfo(float).tiny)
            dry_variance = max(float(model.var_[dry_index][index]), np.finfo(float).tiny)
            rain_log_likelihood = -0.5 * (
                math.log(2 * math.pi * rain_variance)
                + ((value - model.theta_[rain_index][index]) ** 2 / rain_variance)
            )
            dry_log_likelihood = -0.5 * (
                math.log(2 * math.pi * dry_variance)
                + ((value - model.theta_[dry_index][index]) ** 2 / dry_variance)
            )
            evidence.append({
                "feature": feature,
                "rain_vs_dry_log_evidence": float(rain_log_likelihood - dry_log_likelihood + prior_delta / len(FEATURES)),
            })
        return {"kind": "naive_bayes_evidence", "features": evidence}

    if name == "Support Vector Machine":
        margin = inference_result(model, frame)["decision_score"]
        return {
            "kind": "svm_margin",
            "margin": margin,
            "meaning": "Signed decision-function margin; not a probability.",
        }

    if name == "Multi-Layer Perceptron":
        scaler = model.named_steps["scaler"]
        classifier = model.named_steps["mlp"]
        activations = scaler.transform(frame)
        layer_means = []
        for weights, biases in zip(classifier.coefs_[:-1], classifier.intercepts_[:-1]):
            activations = np.maximum(0, activations @ weights + biases)
            layer_means.append(float(activations.mean()))
        output = activations @ classifier.coefs_[-1] + classifier.intercepts_[-1]
        output_score = 1 / (1 + np.exp(-np.clip(output, -700, 700)))
        return {
            "kind": "mlp_activations",
            "architecture": [len(FEATURES), *classifier.hidden_layer_sizes, 1],
            "hidden_layer_mean_activations": layer_means,
            "binary_output_score": float(output_score[0][0]),
            "meaning": "Actual forward-pass activations; the output score is not calibrated.",
        }

    return {"kind": "unavailable"}


def test_sample(index):
    data = load_dataset()
    if index < 0 or index >= len(data) - TEST_START:
        return None, data
    return data.iloc[TEST_START + index], data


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
        "funnel": {
            "unique_observation_dates": int(provenance["record_count"]),
            "complete_daily_observations": 6244,
            "eligible_classification_samples": len(data),
            "experimental_samples": 3848,
            "excluded_for_incomplete_observations": int(provenance["record_count"]) - 6244,
            "excluded_without_next_day_target": 6244 - len(data),
            "purged_at_partition_boundaries": len(data) - 3848,
        },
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


@APP.get("/api/seasonal-patterns")
def seasonal_patterns():
    data = load_dataset()
    patterns = (
        data.assign(month=data["date"].dt.month)
        .groupby("month")
        .agg(
            eligible_samples=("NEXT_DAY_RAIN", "size"),
            rain_days=("NEXT_DAY_RAIN", "sum"),
            mean_tmax_c=("TMAX", "mean"),
            mean_tmin_c=("TMIN", "mean"),
        )
        .reset_index()
    )
    patterns["rain_rate"] = patterns["rain_days"] / patterns["eligible_samples"]
    return jsonify(patterns.round(4).to_dict(orient="records"))


@APP.get("/api/test-samples")
def test_samples():
    data = load_dataset()
    limit = min(max(int(request.args.get("limit", 578)), 1), len(data) - TEST_START)
    offset = min(max(int(request.args.get("offset", 0)), 0), len(data) - TEST_START - 1)
    test = data.iloc[TEST_START:].iloc[offset:offset + limit]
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
        "available": list(MODEL_ORDER),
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
    if not math.isclose(values[2], values[0] - values[1], rel_tol=0, abs_tol=0.11):
        return None, {"error": "Temperature range must equal maximum minus minimum temperature", "invalid": "TEMP_RANGE"}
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
        model = load_model(model_name)
    except (OSError, EOFError, ImportError, AttributeError, TypeError, ValueError) as error:
        return jsonify({
            "error": "This trained model is unavailable in the current runtime.",
            "detail": str(error),
        }), 503
    frame = pd.DataFrame([values], columns=FEATURES).to_numpy()
    result = inference_result(model, frame)
    return jsonify({
        "model": model_name,
        **result,
        "score_note": "Model scores are uncalibrated research outputs and are not forecast probabilities.",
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
    sample, data = test_sample(test_index)
    if sample is None:
        return jsonify({"error": "Test index is outside the held-out partition"}), 400
    if model_name not in MODEL_FILES:
        return jsonify({"error": "Unknown model"}), 400
    try:
        model = load_model(model_name)
    except (OSError, EOFError, ImportError, AttributeError, TypeError, ValueError) as error:
        return jsonify({
            "error": "This trained model is unavailable in the current runtime.",
            "detail": str(error),
        }), 503
    frame = pd.DataFrame([[sample[name] for name in FEATURES]], columns=FEATURES).to_numpy()
    result = inference_result(model, frame)
    outcome = int(sample["NEXT_DAY_RAIN"])
    return jsonify({
        "model": model_name,
        "date": sample["date"].strftime("%Y-%m-%d"),
        **result,
        "score_note": "Model scores are uncalibrated research outputs and are not forecast probabilities.",
        "recorded_outcome": outcome,
        "recorded_label": "Rain" if outcome == 1 else "No rain",
        "context": "Academic historical-weather classifier; not an operational forecast",
    })


@APP.post("/api/experiment")
def experiment():
    payload = request.get_json(silent=True) or {}
    try:
        test_index = int(payload["test_index"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "A valid test index is required"}), 400

    sample, _ = test_sample(test_index)
    if sample is None:
        return jsonify({"error": "Test index is outside the held-out partition"}), 400

    frame = pd.DataFrame([[sample[name] for name in FEATURES]], columns=FEATURES).to_numpy()
    comparisons = []
    for name in MODEL_ORDER:
        try:
            model = load_model(name)
        except (OSError, EOFError, ImportError, AttributeError, TypeError, ValueError) as error:
            return jsonify({
                "error": f"The {name} model is unavailable in the current runtime.",
                "detail": str(error),
            }), 503
        comparisons.append({
            "model": name,
            **inference_result(model, frame),
            "explanation": explain_prediction(name, model, frame),
        })

    return jsonify({
        "test_index": test_index,
        "date": sample["date"].strftime("%Y-%m-%d"),
        "recorded_outcome": int(sample["NEXT_DAY_RAIN"]),
        "recorded_label": "Rain" if sample["NEXT_DAY_RAIN"] else "No rain",
        "observations": {name: float(sample[name]) for name in FEATURES},
        "models": comparisons,
        "context": "One held-out historical observation passed through all four committed classifiers. This is not a live forecast.",
    })


@APP.get("/")
def index():
    return render_template("index.html")


if __name__ == "__main__":
    APP.run(host="127.0.0.1", port=5000, debug=False)
