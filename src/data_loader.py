"""Simple data loader + preprocessing utilities for training.
Assumptions:
- Input is one CSV file with a label column (categorical).
- Basic preprocessing: fillna, label encoding for target, drop non-numeric columns.
"""
from __future__ import annotations

import os
from typing import Tuple
import pandas as pd
from sklearn.model_selection import train_test_split


def load_csv(path: str) -> pd.DataFrame:
    if os.path.isdir(path):
        # try to find a CSV inside
        files = [os.path.join(path, f) for f in os.listdir(path) if f.endswith(".csv")]
        if not files:
            raise FileNotFoundError(f"No CSV files found in directory {path}")
        path = files[0]

    if not os.path.exists(path):
        raise FileNotFoundError(f"Data file not found: {path}")

    df = pd.read_csv(path)
    return df


def prepare_data(df: pd.DataFrame, label_col: str) -> Tuple[pd.DataFrame, pd.Series]:
    if label_col not in df.columns:
        raise ValueError(f"Label column '{label_col}' not found in data")

    df = df.copy()
    # fill missing
    df = df.fillna(0)

    y = df[label_col]
    X = df.drop(columns=[label_col])

    # keep only numeric features for simplicity
    X = X.select_dtypes(include=["number"]) 

    # if there is no numeric features, try to convert
    if X.shape[1] == 0:
        X = pd.get_dummies(df.drop(columns=[label_col]))

    return X, y


def load_train_test(path: str, label_col: str, test_size=0.2, random_state=42):
    df = load_csv(path)
    X, y = prepare_data(df, label_col)

    # encode target if categorical
    if y.dtype == object or not pd.api.types.is_numeric_dtype(y):
        y = y.astype("category").cat.codes

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y if len(y.unique())>1 else None
    )

    return X_train, X_test, y_train, y_test
