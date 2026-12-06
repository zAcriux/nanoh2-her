"""Entrenar, persistir, sugerir y actualizar sin usar autoetiquetas."""

import hashlib
import json
import math
import platform
from pathlib import Path

import numpy as np

from . import __version__
from .data import TARGETS, columns, fingerprint, read_csv, total_pgm_pct, validate, write_csv, write_json
from .model import (Encoder, conformal_quantile, fit_network, make_splits, nearest_distances,
                    predict_ensemble, regression_metrics)


def new_output(path):
    path = Path(path)
    if path.exists() and any(path.iterdir()):
        raise ValueError(f"La carpeta {path} ya contiene archivos. Usa una salida nueva para conservar el historial.")
    path.mkdir(parents=True, exist_ok=True)
    return path


def train(rows, cfg, out, previous_splits=None, parent=None):
    rows = validate(rows, cfg, labeled=True)
    splits = make_splits(rows, cfg["coverage"], cfg["seed"], previous_splits)
    subsets = {part: [r for r in rows if splits[r["group_id"]] == part]
               for part in ["train", "validation", "calibration", "test"]}
    enc = Encoder().fit(subsets["train"])
    x = {part: enc.transform(rs) for part, rs in subsets.items()}
    y = {part: np.array([[r[k] for k in TARGETS] for r in rs]) for part, rs in subsets.items()}
    ymean, yscale = y["train"].mean(axis=0), y["train"].std(axis=0)
    yscale = np.maximum(yscale, [1., .1, .1])
    group_ids = np.array([r["group_id"] for r in subsets["train"]])
    networks, histories = [], []
    for member in range(cfg["ensemble_size"]):
        params, history = fit_network(x["train"], (y["train"] - ymean) / yscale,
                                     x["validation"], (y["validation"] - ymean) / yscale,
                                     group_ids, cfg, cfg["seed"] + 1009 * member)
        networks.append(params)
        histories.append(history)
    floor = np.maximum(.05 * yscale, [.5, .05, .1])
    mu_cal, sd_cal = predict_ensemble(networks, x["calibration"], ymean, yscale)
    q = conformal_quantile(y["calibration"], mu_cal, sd_cal, floor,
                          np.array([r["group_id"] for r in subsets["calibration"]]), cfg["coverage"])
    mu, sd = predict_ensemble(networks, x["test"], ymean, yscale)
    radius = q * np.maximum(sd, floor)
    # Baseline lineal regularizado; se ajusta solo con train.
    xt = np.column_stack([np.ones(len(x["train"])), x["train"]])
    reg = np.eye(xt.shape[1])
    reg[0, 0] = 0
    ridge = np.linalg.solve(xt.T @ xt + reg, xt.T @ ((y["train"] - ymean) / yscale))
    baseline = np.column_stack([np.ones(len(mu)), x["test"]]) @ ridge * yscale + ymean
    covered = np.all(np.abs(y["test"] - mu) <= radius, axis=1)
    test_groups = np.array([r["group_id"] for r in subsets["test"]])
    group_covered = [bool(covered[test_groups == g].all()) for g in np.unique(test_groups)]
    nn_metrics, ridge_metrics = regression_metrics(y["test"], mu), regression_metrics(y["test"], baseline)
    warnings = [f"La red no mejora el MAE del baseline ridge para {k}." for k in TARGETS
                if nn_metrics[k]["mae"] >= ridge_metrics[k]["mae"]]
    if rows[0]["data_kind"] == "synthetic":
        warnings.insert(0, "DEMOSTRACION SINTETICA: estas métricas no validan materiales reales.")
    if len(rows) < 200:
        warnings.append("Conjunto pequeño: examinar la variabilidad entre particiones antes de decisiones científicas.")
    if np.mean(group_covered) < cfg["coverage"]:
        warnings.append("La cobertura observada en prueba es inferior al objetivo nominal; los intervalos requieren evaluación adicional.")
    if parent is not None:
        warnings.append("Se reutilizó la calibración después de una adquisición adaptativa; la garantía original de cobertura conformal no se conserva necesariamente.")
    distance_threshold = float(np.quantile(nearest_distances(x["validation"], x["train"]), .95))
    metrics = {
        "data_kind": rows[0]["data_kind"], "rows": len(rows),
        "split_counts": {p: {"rows": len(rs), "groups": len({r["group_id"] for r in rs})} for p, rs in subsets.items()},
        "neural_ensemble_test": nn_metrics, "ridge_test": ridge_metrics,
        "train_mean_test": regression_metrics(y["test"], np.broadcast_to(ymean, mu.shape)),
        "nominal_joint_group_coverage": cfg["coverage"],
        "observed_joint_group_coverage_test": float(np.mean(group_covered)),
        "mean_interval_width_test": dict(zip(TARGETS, (2 * radius.mean(axis=0)).tolist())),
        "warnings": warnings,
    }
    out = new_output(out)
    arrays = {"ymean": ymean, "yscale": yscale, "sigma_floor": floor, "ridge": ridge, "x_train": x["train"]}
    for member, params in enumerate(networks):
        arrays.update({f"net_{member}_{j}": value for j, value in enumerate(params)})
    np.savez_compressed(out / "weights.npz", **arrays)
    canonical_data = json.dumps(rows, sort_keys=True, ensure_ascii=False).encode("utf-8")
    write_json(out / "metadata.json", {
        "format_version": 1, "software_version": __version__, "python_version": platform.python_version(),
        "numpy_version": np.__version__, "config": cfg, "encoder": enc.to_dict(),
        "parameter_arrays_per_network": len(networks[0]),
        "trainable_parameters_per_network": sum(int(p.size) for p in networks[0]), "conformal_q": q,
        "domain_distance_threshold": distance_threshold, "data_kind": rows[0]["data_kind"],
        "training_data_sha256": hashlib.sha256(canonical_data).hexdigest(), "parent": str(parent) if parent else None,
    })
    write_json(out / "splits.json", splits)
    write_json(out / "metrics.json", metrics)
    write_json(out / "learning_curves.json", histories)
    write_csv(out / "experiments.csv", rows, columns(cfg))
    predictions = []
    for i, row in enumerate(subsets["test"]):
        result = {"experiment_id": row["experiment_id"], "group_id": row["group_id"], "data_kind": row["data_kind"]}
        for j, k in enumerate(TARGETS):
            result.update({f"observed_{k}": y["test"][i, j], f"predicted_{k}": mu[i, j],
                           f"lower_{k}": mu[i, j] - radius[i, j], f"upper_{k}": mu[i, j] + radius[i, j]})
        predictions.append(result)
    write_csv(out / "test_predictions.csv", predictions, predictions[0])
    return metrics


class Bundle:
    def __init__(self, path):
        self.path = Path(path)
        self.meta = json.loads((self.path / "metadata.json").read_text(encoding="utf-8"))
        if self.meta["format_version"] != 1:
            raise ValueError("Formato de modelo no compatible.")
        self.cfg = self.meta["config"]
        self.enc = Encoder.from_dict(self.meta["encoder"])
        with np.load(self.path / "weights.npz", allow_pickle=False) as archive:
            self.arrays = {k: archive[k] for k in archive.files}
        self.networks = [[self.arrays[f"net_{i}_{j}"] for j in range(self.meta["parameter_arrays_per_network"])]
                         for i in range(self.cfg["ensemble_size"])]
        self.rows = validate(read_csv(self.path / "experiments.csv"), self.cfg)
        self.splits = json.loads((self.path / "splits.json").read_text(encoding="utf-8"))

    def predict(self, rows):
        x = self.enc.transform(rows)
        mu, sd = predict_ensemble(self.networks, x, self.arrays["ymean"], self.arrays["yscale"])
        radius = self.meta["conformal_q"] * np.maximum(sd, self.arrays["sigma_floor"])
        return mu, sd, radius, x


def suggest(bundle, candidates, out, batch_size=8, beta=1.0, diversity=0.25):
    if batch_size < 1 or beta < 0 or diversity < 0 or not all(math.isfinite(v) for v in [beta, diversity]):
        raise ValueError("batch_size debe ser positivo; beta y diversity deben ser finitos y no negativos.")
    rows = validate(candidates, bundle.cfg, labeled=False)
    if {r["data_kind"] for r in rows} != {bundle.meta["data_kind"]}:
        raise ValueError("Candidatos y modelo deben tener el mismo data_kind; no aplicar un modelo sintético a experimentos reales.")
    cfg = bundle.cfg
    known_ids = {r["experiment_id"] for r in bundle.rows}
    known_features = {fingerprint(r) for r in bundle.rows}
    excluded, eligible, seen = [], [], set()
    for row in rows:
        reasons = bundle.enc.domain_reasons(row)
        fp = fingerprint(row)
        if row["experiment_id"] in known_ids or fp in known_features:
            reasons.append("ya_medido")
        if fp in seen:
            reasons.append("duplicado_en_candidatos")
        seen.add(fp)
        if total_pgm_pct(row) > cfg["constraints"]["max_total_pgm_wt_pct"]:
            reasons.append("exceso_metales_preciosos")
        cost_cap = cfg["constraints"]["max_estimated_cost_usd_g"]
        if cost_cap is not None and (row["estimated_cost_usd_g"] == "" or row["estimated_cost_usd_g"] > cost_cap):
            reasons.append("costo_ausente_o_excesivo")
        if reasons:
            excluded.append(dict(row, exclusion_reason=";".join(reasons)))
        else:
            eligible.append(row)
    scored, feature_vectors = [], []
    if eligible:
        mu, sd, radius, x = bundle.predict(eligible)
        distances = nearest_distances(x, bundle.arrays["x_train"])
        for i, row in enumerate(eligible):
            reasons = []
            if distances[i] > bundle.meta["domain_distance_threshold"]:
                reasons.append("lejano_a_datos_entrenamiento")
            if mu[i, 0] < 0 or not 0 <= mu[i, 1] <= 100 or mu[i, 2] < 0:
                reasons.append("prediccion_no_fisica")
            # Límites inferiores calibrados, no solo medias puntuales.
            if mu[i, 1] - radius[i, 1] < cfg["constraints"]["min_faradaic_efficiency_pct"]:
                reasons.append("eficiencia_no_satisface_limite_inferior")
            if mu[i, 2] - radius[i, 2] < cfg["constraints"]["min_current_retention_pct"]:
                reasons.append("retencion_no_satisface_limite_inferior")
            result = dict(row, total_pgm_wt_pct=total_pgm_pct(row), domain_distance=float(distances[i]),
                          acquisition_lcb_mv=float(mu[i, 0] - beta * sd[i, 0]))
            for j, k in enumerate(TARGETS):
                result.update({f"predicted_{k}": float(mu[i, j]), f"ensemble_sd_{k}": float(sd[i, j]),
                               f"lower_{k}": float(mu[i, j] - radius[i, j]), f"upper_{k}": float(mu[i, j] + radius[i, j])})
            if reasons:
                excluded.append(dict(result, exclusion_reason=";".join(reasons)))
            else:
                scored.append(result)
                feature_vectors.append(x[i])
    # LCB bajo favorece actividad prevista e incertidumbre; penaliza cercanía al lote elegido.
    selected, available = [], list(range(len(scored)))
    while available and len(selected) < batch_size:
        def batch_score(i):
            penalty = 0.0
            if selected:
                d2 = min(float(np.mean((feature_vectors[i] - feature_vectors[j])**2)) for j in selected)
                penalty = diversity * bundle.arrays["yscale"][0] * math.exp(-d2)
            return scored[i]["acquisition_lcb_mv"] + penalty
        chosen = min(available, key=batch_score)
        scored[chosen]["batch_score_mv"] = float(batch_score(chosen))
        scored[chosen]["selection_rank"] = len(selected) + 1
        selected.append(chosen)
        available.remove(chosen)
    out = new_output(out)
    extra = ["total_pgm_wt_pct", "domain_distance", "acquisition_lcb_mv"] + [
        f"{prefix}_{k}" for k in TARGETS for prefix in ["predicted", "ensemble_sd", "lower", "upper"]]
    write_csv(out / "recommended.csv", [scored[i] for i in selected], columns(cfg) + extra + ["batch_score_mv", "selection_rank"])
    write_csv(out / "ranked.csv", sorted(scored, key=lambda r: r["acquisition_lcb_mv"]), columns(cfg) + extra)
    write_csv(out / "excluded.csv", excluded, columns(cfg) + extra + ["exclusion_reason"])
    # Sin predicciones en las columnas de resultados: se rellenan solo con mediciones.
    measurement_rows = [dict(scored[i], **{k: "" for k in TARGETS}) for i in selected]
    write_csv(out / "measurement_template.csv", measurement_rows, columns(cfg))
    summary = {"data_kind": bundle.meta["data_kind"], "candidates": len(rows), "feasible": len(scored),
               "excluded": len(excluded), "recommended": len(selected), "beta": beta,
               "note": "Intervalos con cobertura marginal por grupos; la selección adaptativa y el cambio de dominio pueden invalidar esa cobertura. Se requiere medición experimental."}
    if not selected:
        summary["message"] = "Ningún candidato satisface los filtros; revisar excluded.csv. No se relajaron restricciones automáticamente."
    write_json(out / "summary.json", summary)
    return summary


def update(bundle, results, out):
    additions = validate(results, bundle.cfg, labeled=True)
    ids = {r["experiment_id"] for r in bundle.rows}
    if any(r["experiment_id"] in ids for r in additions):
        raise ValueError("La actualización contiene experiment_id ya registrados. Cada medición nueva necesita un ID único.")
    # No incorporar nuevas observaciones a grupos reservados: conservar la evaluación inicial.
    if any(bundle.splits.get(r["group_id"], "train") != "train" for r in additions):
        raise ValueError("No añadir réplicas a grupos de validación, calibración o prueba en una actualización. Usa un grupo experimental nuevo o inicia una campaña de evaluación nueva.")
    return train(bundle.rows + additions, bundle.cfg, out, previous_splits=bundle.splits, parent=bundle.path.resolve())
