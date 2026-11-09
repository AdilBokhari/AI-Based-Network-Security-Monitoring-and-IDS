"""Small symmetric dense autoencoders; unrestricted output for standardized input."""
import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
import random
import numpy as np
import torch
from torch import nn


def configure(seed=42, cpu_threads=2, device='auto'):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.set_num_threads(cpu_threads)
    torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    selected = 'cuda' if device == 'auto' and torch.cuda.is_available() else device
    if selected == 'auto':
        selected = 'cpu'
    return torch.device(selected)


class DenseAutoencoder(nn.Module):
    def __init__(self, input_dim, hidden=(48, 24), bottleneck=8):
        super().__init__()
        hidden = list(hidden)
        if not hidden or not all(isinstance(d, int) and d > 0 for d in [input_dim, *hidden, bottleneck]):
            raise ValueError('Positive integer dimensions and nonempty hidden layers required')
        if len(hidden) != 2 or not input_dim > hidden[0] > hidden[1] > bottleneck:
            raise ValueError('Require input > hidden[0] > hidden[1] > bottleneck')
        self.configuration = {'input_dim': input_dim, 'hidden': hidden, 'bottleneck': bottleneck}
        self.dimensions = [input_dim, *hidden, bottleneck, *reversed(hidden), input_dim]
        layers = []
        for i, (a, b) in enumerate(zip(self.dimensions[:-1], self.dimensions[1:])):
            layers.append(nn.Linear(a, b))
            if i < len(self.dimensions) - 2:
                layers.append(nn.ReLU())
        self.network = nn.Sequential(*layers)

    def forward(self, x):
        if x.ndim != 2 or x.shape[1] != self.configuration['input_dim']:
            raise ValueError('Input does not match fixed feature dimension')
        return self.network(x)
