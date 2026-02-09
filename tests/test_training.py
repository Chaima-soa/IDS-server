import os
import json
import pandas as pd
from pathlib import Path

from src.train_model import train


def test_training_end_to_end(tmp_path):
    # create small dataset
    df = pd.DataFrame({
        'f1': [0,1,0,1,0,1,1,0],
        'f2': [10,12,9,11,7,6,13,8],
        'label': [0,1,0,1,0,1,1,0]
    })

    data_file = tmp_path / "data.csv"
    df.to_csv(data_file, index=False)

    cfg = {
        'data': {
            'path': str(data_file),
            'label_column': 'label',
            'test_size': 0.25,
            'random_state': 42
        },
        'model': {
            'type': 'random_forest',
            'random_forest': {'n_estimators': 10, 'max_depth': 5}
        },
        'training': {
            'cv': None,
            'scoring': 'f1'
        },
        'output': {
            'model_dir': str(tmp_path / 'models'),
            'model_name': 'model.pkl',
            'metrics_file': str(tmp_path / 'metrics.json')
        }
    }

    cfg_file = tmp_path / "cfg.yaml"
    import yaml
    with open(cfg_file, 'w') as f:
        yaml.safe_dump(cfg, f)

    model_path, metrics = train(str(cfg_file))

    assert os.path.exists(model_path)
    assert 'accuracy' in metrics
    # accuracy should be reasonable on this synthetic problem
    assert metrics['accuracy'] >= 0.5
