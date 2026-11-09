from pathlib import Path
import numpy as np
import pytest
import torch
from anomaly_detection.autoencoder import DenseAutoencoder, configure
from anomaly_detection.train import train_candidate, assert_normal_training
from models.io import read_json


@pytest.mark.parametrize('dimension,hidden,bottleneck', [(56, [48, 24], 8), (76, [64, 32], 16), (79, [48, 24], 8)])
def test_dimensions(dimension, hidden, bottleneck):
    model = DenseAutoencoder(dimension, hidden, bottleneck)
    assert model(torch.zeros(7, dimension)).shape == (7, dimension)
    assert model.dimensions[3] == bottleneck
    assert isinstance(model.network[-1], torch.nn.Linear)
    with pytest.raises(ValueError, match='feature dimension'):
        model(torch.zeros(7, dimension + 1))


def test_architecture_rejects_non_bottleneck():
    with pytest.raises(ValueError):
        DenseAutoencoder(10, [12, 6], 3)


def test_training_normal_only_and_reproducible(tmp_path):
    settings = read_json(Path(__file__).parents[1] / 'configs/autoencoder.json')
    settings.update(device='cpu', max_epochs=6, patience=3, batch_size=64, inference_batch_size=128)
    rng = np.random.default_rng(42)
    # Structured normal manifold: duplicated small latent vectors.
    latent = rng.normal(size=(512, 2)).astype('float32')
    X = np.tile(latent, (1, 10))
    val = np.tile(rng.normal(size=(128, 2)), (1, 10)).astype('float32')
    architecture = {'id': 'synthetic', 'hidden': [12, 6], 'bottleneck': 2}
    model, info = train_candidate(X, np.zeros(len(X)), val, architecture, settings, tmp_path/'a.pt')
    again, other = train_candidate(X, np.zeros(len(X)), val, architecture, settings, tmp_path/'b.pt')
    assert info['history'][-1]['train_mse'] < info['history'][0]['train_mse']
    assert info['best_validation_mse'] == min(row['validation_mse'] for row in info['history'])
    assert info['normal_training_rows'] == len(X)
    assert info['best_validation_mse'] == other['best_validation_mse']
    for key, value in model.state_dict().items():
        assert torch.equal(value, again.state_dict()[key])
    with pytest.raises(ValueError, match='benign training'):
        train_candidate(X, np.ones(len(X)), val, architecture, settings, tmp_path/'bad.pt')


@pytest.mark.parametrize('labels,group,split', [([0, 1], None, 'train'), ([0], [1], 'train'), ([0], None, 'test'), ([], None, 'train')])
def test_training_guards(labels, group, split):
    with pytest.raises(ValueError):
        assert_normal_training(labels, group, split)
