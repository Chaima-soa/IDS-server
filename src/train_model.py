"""Train a simple ML model (RandomForest) using config file `config/train.yaml`.
Usage: python -m src.train_model --config config/train.yaml
"""
from __future__ import annotations

import argparse
import os
import yaml
import json
from pathlib import Path
try:
    from joblib import dump
except ImportError as e:
    raise ImportError("Missing dependency 'joblib'. Run: pip install -r requirements.txt") from e

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import cross_val_score

try:
    # preferred when run as module: python -m src.train_model
    from .data_loader import load_train_test
except Exception:
    # fallback when running directly: python src/train_model.py
    from data_loader import load_train_test


def train(config_path: str):
    # resolve config path (try project root when running from src/)
    cfg_path = Path(config_path)
    if not cfg_path.exists():
        alt = Path(__file__).resolve().parents[1] / config_path
        if alt.exists():
            cfg_path = alt
        else:
            raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(cfg_path, "r") as f:
        cfg = yaml.safe_load(f)

    data_cfg = cfg.get("data", {})
    model_cfg = cfg.get("model", {})
    out_cfg = cfg.get("output", {})
    training_cfg = cfg.get("training", {})

    # normalize output paths relative to project root
    project_root = Path(__file__).resolve().parents[1]
    model_dir = Path(out_cfg.get("model_dir", "models"))
    if not model_dir.is_absolute():
        model_dir = project_root / model_dir
    model_dir.mkdir(parents=True, exist_ok=True)
    out_cfg["model_dir"] = str(model_dir)

    # normalize metrics file path
    metrics_file = out_cfg.get("metrics_file")
    if metrics_file:
        mf = Path(metrics_file)
        if not mf.is_absolute():
            mf = project_root / mf
        out_cfg["metrics_file"] = str(mf)

    # resolve data path relative to project root if needed
    data_path = Path(data_cfg.get("path"))
    if not data_path.exists():
        alt = project_root / data_path
        if alt.exists():
            data_path = alt
    X_train, X_test, y_train, y_test = load_train_test(
        str(data_path),
        data_cfg.get("label_column"),
        test_size=data_cfg.get("test_size", 0.2),
        random_state=data_cfg.get("random_state", 42),
    )

    model_type = model_cfg.get("type", "random_forest")

    if model_type == "random_forest":
        rf_cfg = model_cfg.get("random_forest", {})
        model = RandomForestClassifier(
            n_estimators=rf_cfg.get("n_estimators", 100),
            max_depth=rf_cfg.get("max_depth", None),
            random_state=42,
            n_jobs=-1
        )
    else:
        raise ValueError("Unsupported model type")

    print("Training model...")
    model.fit(X_train, y_train)

    cv = training_cfg.get("cv")
    if cv:
        try:
            # determine min class size to avoid cv > min_class_count
            import numpy as _np
            classes, counts = _np.unique(_np.asarray(y_train), return_counts=True)
            min_count = int(counts.min())
            cv_used = cv
            if min_count < cv:
                cv_used = min_count
                if cv_used < 2:
                    print(f"Warning: not enough samples per class for cross-validation (min_count={min_count}); skipping CV")
                    cv_used = None
                else:
                    print(f"Warning: reducing cv from {cv} to {cv_used} due to class sample counts")

            if cv_used:
                print(f"Cross-validating (cv={cv_used})...")
                scores = cross_val_score(model, X_train, y_train, cv=cv_used, scoring=training_cfg.get("scoring", "f1"))
                print(f"CV scores: {scores}")
        except Exception as e:
            print(f"Warning: cross-validation failed: {e}")

    model_path = os.path.join(out_cfg.get("model_dir", "models"), out_cfg.get("model_name", "model.pkl"))
    dump(model, model_path)
    print(f"Model saved to {model_path}")

    # simple evaluation on hold-out
    y_pred = model.predict(X_test)
    acc = np.mean(y_pred == y_test)
    metrics = {"accuracy": float(acc)}

    metrics_file = out_cfg.get("metrics_file")
    if metrics_file:
        metrics_path = Path(metrics_file)
        metrics_path.parent.mkdir(parents=True, exist_ok=True)
        with open(metrics_path, "w") as f:
            json.dump(metrics, f, indent=2)
        print(f"Metrics saved to {metrics_path}")

    return model_path, metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config/train.yaml", help="Path to train config YAML")
    args = parser.parse_args()

    train(args.config)
