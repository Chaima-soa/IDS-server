"""Evaluation helper to load a saved model and report metrics."""
from __future__ import annotations

import argparse
import json
import os
try:
    from joblib import load
except ImportError as e:
    raise ImportError("Missing dependency 'joblib'. Run: pip install -r requirements.txt") from e
import pandas as pd
from sklearn.metrics import classification_report, roc_auc_score, accuracy_score

try:
    # when run as module
    from .data_loader import load_csv, prepare_data
except Exception:
    # fallback when running directly
    from data_loader import load_csv, prepare_data


def evaluate(model_path: str, data_path: str, label_col: str):
    # resolve paths relative to project root when needed
    project_root = Path(__file__).resolve().parents[1]

    mp = Path(model_path)
    if not mp.exists():
        alt = project_root / mp
        if alt.exists():
            mp = alt
        else:
            raise FileNotFoundError(model_path)

    model = load(str(mp))

    dp = Path(data_path)
    if not dp.exists():
        alt = project_root / dp
        if alt.exists():
            dp = alt
    df = load_csv(str(dp))
    X, y = prepare_data(df, label_col)

    if y.dtype == object or not pd.api.types.is_numeric_dtype(y):
        y = y.astype("category").cat.codes

    y_pred = model.predict(X)
    out = {
        "accuracy": float(accuracy_score(y, y_pred)),
        "report": classification_report(y, y_pred, output_dict=True)
    }

    try:
        if hasattr(model, "predict_proba") and len(set(y)) == 2:
            y_score = model.predict_proba(X)[:, 1]
            out["roc_auc"] = float(roc_auc_score(y, y_score))
    except Exception:
        pass

    print(json.dumps(out, indent=2))
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="models/model.pkl")
    p.add_argument("--data", default="logs/features.csv")
    p.add_argument("--label", default="label")
    args = p.parse_args()

    evaluate(args.model, args.data, args.label)
