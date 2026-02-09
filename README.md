NIDS Server Project
===================

This repository contains a simple Network Intrusion Detection System (NIDS) server.

Machine Learning Training (Quickstart) ✅

- Prepare a CSV of features in `logs/features.csv` with a `label` column (0 = normal, 1 = intrusion).
- Edit `config/train.yaml` to set paths and model parameters.
- Train a model:

```bash
python -m src.train_model --config config/train.yaml
```

- Evaluate with:

```bash
python -m src.evaluate --model models/model.pkl --data logs/features.csv --label label
```

- Enable ML in `config/server_config.yaml` by setting `ml.enabled: true` and `ml.model_path`.

Note: The simple packet->feature extraction in `src/nids_engine.py` is a minimal example and must be adapted to match your training features for production use.

# IDS-server
