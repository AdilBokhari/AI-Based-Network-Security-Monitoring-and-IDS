"""Every eligible normal row once per epoch; benign validation early stopping."""
from pathlib import Path
from time import perf_counter
import numpy as np
import torch
from torch import nn
from .autoencoder import DenseAutoencoder, configure
from .reconstruction import score_records, synchronize


def assert_normal_training(binary_labels, mixed_group=None, split='train'):
    labels = np.asarray(binary_labels)
    if split != 'train' or len(labels) == 0 or not np.all(labels == 0):
        raise ValueError('Training accepts verified benign training records only')
    if mixed_group is not None and np.any(np.asarray(mixed_group) != 0):
        raise ValueError('Mixed attack groups cannot enter normal training')


def train_candidate(X, binary_labels, X_validation_normal, architecture, settings, checkpoint):
    assert_normal_training(binary_labels)
    if not len(X_validation_normal):
        raise ValueError('Benign validation records required')
    device = configure(settings['seed'], settings['cpu_threads'], settings['device'])
    hidden = [min(architecture['hidden'][0], X.shape[1] - 8), architecture['hidden'][1]]
    model = DenseAutoencoder(X.shape[1], hidden, architecture['bottleneck']).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=settings['learning_rate'])
    loss_fn = nn.MSELoss()
    rng = np.random.default_rng(settings['seed'])
    history = []
    best = float('inf')
    best_epoch = 0
    stale = 0
    Path(checkpoint).parent.mkdir(parents=True, exist_ok=True)
    start_time = perf_counter()
    for epoch in range(1, settings['max_epochs'] + 1):
        tick = perf_counter()
        model.train()
        loss_sum = torch.zeros((), device=device, dtype=torch.float64)
        batch_size = settings['batch_size']
        # Block order plus within-block shuffle: all rows exactly once, bounded copies.
        for start in rng.permutation(np.arange(0, len(X), batch_size)):
            block = np.array(X[start:min(start + batch_size, len(X))], copy=True)
            block = block[rng.permutation(len(block))]
            tensor = torch.as_tensor(block, device=device)
            optimizer.zero_grad(set_to_none=True)
            loss = loss_fn(model(tensor), tensor)
            if not torch.isfinite(loss):
                raise ValueError('Nonfinite training loss; revise training-only numerical preparation')
            loss.backward()
            optimizer.step()
            loss_sum += loss.detach().double() * len(block)
        synchronize(device)
        train_loss = float(loss_sum.cpu()) / len(X)
        errors, _ = score_records(model, X_validation_normal, settings['inference_batch_size'], device)
        validation_loss = float(errors.mean())
        if not np.isfinite(validation_loss):
            raise ValueError('Nonfinite validation loss')
        # Always checkpoint the absolute best; patience uses separate min-delta anchor.
        if validation_loss < best:
            best = validation_loss
            best_epoch = epoch
            torch.save(model.state_dict(), checkpoint)
        if epoch == 1 or validation_loss < patience_best - settings['min_delta']:
            patience_best = validation_loss
            stale = 0
        else:
            stale += 1
        row = {'epoch': epoch, 'train_mse': train_loss, 'validation_mse': validation_loss,
               'seconds': perf_counter() - tick}
        history.append(row)
        print(f"  {architecture['id']} epoch={epoch} train={train_loss:.7g} benign_val={validation_loss:.7g} sec={row['seconds']:.2f}", flush=True)
        if stale >= settings['patience']:
            break
    synchronize(device)
    duration = perf_counter() - start_time
    model.load_state_dict(torch.load(checkpoint, map_location=device, weights_only=True))
    model.eval()
    return model, {'architecture_id': architecture['id'], 'architecture': model.configuration,
                   'dimensions': model.dimensions, 'parameter_count': sum(p.numel() for p in model.parameters()),
                   'epochs_completed': len(history), 'best_epoch': best_epoch,
                   'best_validation_mse': best, 'training_seconds': duration,
                   'normal_training_rows': len(X), 'normal_validation_rows': len(X_validation_normal),
                   'history': history, 'device': str(device), 'test_used_for_selection': False}
