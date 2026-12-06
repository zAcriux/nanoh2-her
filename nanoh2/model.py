"""MLP multisalida, ensemble, baseline y calibración por grupos."""

import copy
import math

import numpy as np

from .data import CATEGORICAL, NUMERIC, TARGETS


class Encoder:
    def fit(self, rows):
        x = np.array([[r[k] for k in NUMERIC] for r in rows], dtype=float)
        self.mean = x.mean(axis=0)
        self.scale = x.std(axis=0)
        self.scale[self.scale < 1e-8] = 1.0
        self.minimum, self.maximum = x.min(axis=0), x.max(axis=0)
        self.categories = {k: sorted({r[k] for r in rows}) for k in CATEGORICAL}
        return self

    def transform(self, rows):
        x = (np.array([[r[k] for k in NUMERIC] for r in rows], dtype=float) - self.mean) / self.scale
        parts = [x]
        for k, vocabulary in self.categories.items():
            unknown = {r[k] for r in rows} - set(vocabulary)
            if unknown:
                raise ValueError(f"Categorías sin ejemplos de entrenamiento en {k}: {unknown}.")
            parts.append(np.array([[float(r[k] == v) for v in vocabulary] for r in rows]))
        return np.concatenate(parts, axis=1)

    def to_dict(self):
        return {k: getattr(self, k).tolist() for k in ["mean", "scale", "minimum", "maximum"]} | {"categories": self.categories}

    @classmethod
    def from_dict(cls, values):
        obj = cls()
        for k in ["mean", "scale", "minimum", "maximum"]:
            setattr(obj, k, np.array(values[k]))
        obj.categories = values["categories"]
        return obj

    def domain_reasons(self, row):
        reasons = []
        for i, k in enumerate(NUMERIC):
            if row[k] < self.minimum[i] - 1e-8 or row[k] > self.maximum[i] + 1e-8:
                reasons.append(f"fuera_rango:{k}")
        for k, vocabulary in self.categories.items():
            if row[k] not in vocabulary:
                reasons.append(f"categoria_desconocida:{k}")
        return reasons


def initialize(dims, rng):
    params = []
    for a, b in zip(dims[:-1], dims[1:]):
        params.extend([rng.normal(0, math.sqrt(2 / (a + b)), (a, b)), np.zeros(b)])
    return params


def forward(params, x):
    activations = [x]
    for i in range(0, len(params), 2):
        z = activations[-1] @ params[i] + params[i + 1]
        activations.append(np.tanh(z) if i < len(params) - 2 else z)
    return activations


def gradients(params, x, y):
    acts = forward(params, x)
    delta = 2 * (acts[-1] - y) / y.size
    grads = [None] * len(params)
    for layer in reversed(range(len(params) // 2)):
        j = 2 * layer
        grads[j] = acts[layer].T @ delta
        grads[j + 1] = delta.sum(axis=0)
        if layer:
            delta = (delta @ params[j].T) * (1 - acts[layer]**2)
    return grads


def fit_network(x, y, xv, yv, group_ids, cfg, seed):
    rng = np.random.default_rng(seed)
    params = initialize([x.shape[1], *cfg["hidden_layers"], y.shape[1]], rng)
    # Bootstrap por grupo para no tratar réplicas como muestras independientes.
    unique = np.unique(group_ids)
    bootstrap = rng.choice(unique, size=len(unique), replace=True)
    sample = np.concatenate([np.flatnonzero(group_ids == g) for g in bootstrap])
    m, v = [np.zeros_like(p) for p in params], [np.zeros_like(p) for p in params]
    best, best_loss, stale, step = copy.deepcopy(params), math.inf, 0, 0
    history = []
    for epoch in range(cfg["epochs"]):
        for idx in np.array_split(rng.permutation(sample), max(1, math.ceil(len(sample) / cfg["batch_size"]))):
            grads = gradients(params, x[idx], y[idx])
            norm = math.sqrt(sum(float(np.sum(g*g)) for g in grads))
            clip = min(1.0, 10 / max(norm, 1e-12))
            step += 1
            for i, (p, grad) in enumerate(zip(params, grads)):
                grad = grad * clip
                m[i] = .9 * m[i] + .1 * grad
                v[i] = .999 * v[i] + .001 * grad**2
                if i % 2 == 0:
                    p *= 1 - cfg["learning_rate"] * cfg["weight_decay"]
                p -= cfg["learning_rate"] * (m[i] / (1 - .9**step)) / (np.sqrt(v[i] / (1 - .999**step)) + 1e-8)
        loss = float(np.mean((forward(params, xv)[-1] - yv)**2))
        if not math.isfinite(loss):
            raise ValueError("Entrenamiento divergente: revisar datos o reducir learning_rate.")
        history.append(loss)
        if loss < best_loss - 1e-7:
            best, best_loss, stale = copy.deepcopy(params), loss, 0
        else:
            stale += 1
        if stale >= cfg["patience"]:
            break
    return best, {"epochs_run": epoch + 1, "best_validation_mse_standardized": best_loss, "validation_loss": history}


def make_splits(rows, coverage, seed, previous=None):
    groups = sorted({r["group_id"] for r in rows})
    if previous is not None:
        if set(previous) - set(groups):
            raise ValueError("Faltan grupos usados por el modelo anterior.")
        return {g: previous.get(g, "train") for g in groups}
    if len(groups) < 30:
        raise ValueError("Se requieren al menos 30 grupos independientes para este prototipo; con menos datos usa un diseño inicial y reúne mediciones. Este mínimo no garantiza precisión.")
    rng = np.random.default_rng(seed)
    rng.shuffle(groups)
    n_other = max(3, round(.15 * len(groups)))
    n_cal = max(round(.15 * len(groups)), math.ceil(1 / (1 - coverage) - 1e-10) - 1)
    if len(groups) - 2 * n_other - n_cal < 10:
        raise ValueError("No hay suficientes grupos para la cobertura solicitada; reúne más datos o reduce coverage.")
    counts = {"test": n_other, "calibration": n_cal, "validation": n_other}
    result, start = {}, 0
    for part, n in counts.items():
        result.update({g: part for g in groups[start:start+n]})
        start += n
    result.update({g: "train" for g in groups[start:]})
    return result


def predict_ensemble(networks, x, mean, scale):
    members = np.stack([forward(p, x)[-1] * scale + mean for p in networks])
    return members.mean(axis=0), members.std(axis=0, ddof=1)


def conformal_quantile(y, mu, sd, floor, groups, coverage):
    normalized = np.abs(y - mu) / np.maximum(sd, floor)
    # Un solo score máximo por grupo y sobre las tres salidas: intervalo conjunto.
    scores = np.array([normalized[groups == g].max() for g in np.unique(groups)])
    rank = math.ceil((len(scores) + 1) * coverage - 1e-10)
    if rank > len(scores):
        raise ValueError("Faltan grupos de calibración independientes para la cobertura solicitada.")
    return float(np.sort(scores)[rank - 1])


def regression_metrics(y, pred):
    result = {}
    for i, name in enumerate(TARGETS):
        error = y[:, i] - pred[:, i]
        ss = float(np.sum((y[:, i] - y[:, i].mean())**2))
        result[name] = {"mae": float(np.mean(np.abs(error))), "rmse": float(np.sqrt(np.mean(error**2))),
                        "r2": float(1 - np.sum(error**2) / ss) if ss > 1e-12 else None}
    return result


def nearest_distances(query, reference):
    # Bloques para limitar memoria al cribar listas de candidatos extensas.
    out = []
    for block in np.array_split(query, max(1, math.ceil(len(query) / 256))):
        sq = np.maximum(0, np.sum(block**2, axis=1)[:, None] + np.sum(reference**2, axis=1)[None, :] - 2 * block @ reference.T)
        out.extend(np.sqrt(np.min(sq, axis=1) / query.shape[1]).tolist())
    return np.array(out)
