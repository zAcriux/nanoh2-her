"""Esquema, validación, protocolo y diseño inicial. Solo depende de NumPy."""

import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np

COMPOSITION = ["matrix_nio_fraction", "matrix_ruo2_fraction", "matrix_bi2o3_fraction"]
NUMERIC = COMPOSITION + [
    "ru_nominal_wt_pct", "pt_nominal_wt_pct", "anneal_temperature_c",
    "anneal_time_h", "loading_mg_cm2",
]
CATEGORICAL = ["support", "functionalization_method"]
TARGETS = ["overpotential_mv", "faradaic_efficiency_pct", "current_retention_pct"]
META = ["experiment_id", "group_id", "source", "data_kind"]


def load_config(path):
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    if not 0 < cfg["coverage"] < 1:
        raise ValueError("coverage debe estar entre 0 y 1.")
    if cfg["ensemble_size"] < 2 or cfg["epochs"] < 1 or cfg["patience"] < 1:
        raise ValueError("Usar al menos 2 redes y epochs/patience positivos.")
    if any(int(v) != v or v < 1 for v in cfg["hidden_layers"]):
        raise ValueError("Las capas deben tener tamaños enteros positivos.")
    if cfg["learning_rate"] <= 0 or cfg["weight_decay"] < 0 or cfg["batch_size"] < 1:
        raise ValueError("Hiperparámetros inválidos.")
    p = cfg["protocol"]
    if p["reaction"] != "HER" or p["potential_reference"] != "RHE":
        raise ValueError("Esta versión requiere HER y referencia RHE.")
    if p["stability_mode"] != "chronoamperometry":
        raise ValueError("current_retention_pct requiere cronoamperometría a potencial fijo.")
    if p["current_density_ma_cm2"] <= 0 or p["stability_duration_h"] <= 0:
        raise ValueError("Densidad de corriente y duración deben ser positivas.")
    for name, limits in cfg["design_ranges"].items():
        if name not in NUMERIC or len(limits) != 2 or not all(math.isfinite(x) for x in limits) or limits[1] < limits[0]:
            raise ValueError(f"Rango inválido: {name}")
    for name in CATEGORICAL:
        if not cfg["design_categories"].get(name):
            raise ValueError(f"Faltan categorías de diseño para {name}.")
    return cfg


def columns(cfg):
    return META + NUMERIC + CATEGORICAL + list(cfg["protocol"]) + ["estimated_cost_usd_g"] + TARGETS


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError("El CSV necesita encabezados únicos.")
        rows = list(reader)
    if not rows:
        raise ValueError("El CSV está vacío; completa primero la plantilla.")
    if any(None in r for r in rows):
        raise ValueError("Hay filas con más valores que encabezados. Usar coma y punto decimal.")
    return rows


def write_csv(path, rows, fields):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(dict.fromkeys(fields)), extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")


def fingerprint(row):
    # Réplicas con los mismos descriptores deben compartir grupo.
    values = [round(float(row[k]), 9) for k in NUMERIC] + [row[k] for k in CATEGORICAL]
    return hashlib.sha256(json.dumps(values).encode()).hexdigest()


def validate(rows, cfg, labeled=True):
    clean, ids, groups_by_features = [], set(), {}
    required = META + NUMERIC + CATEGORICAL + list(cfg["protocol"]) + (TARGETS if labeled else [])
    for line, original in enumerate(rows, 2):
        r = {k: v.strip() if isinstance(v, str) else v for k, v in original.items()}
        missing = [k for k in required if r.get(k) in (None, "")]
        if missing:
            raise ValueError(f"Fila {line}: faltan {', '.join(missing)}.")
        if r["experiment_id"] in ids:
            raise ValueError(f"experiment_id duplicado: {r['experiment_id']}")
        ids.add(r["experiment_id"])
        if r["data_kind"] not in ("experimental", "synthetic"):
            raise ValueError("data_kind debe ser experimental o synthetic.")
        if labeled and r["data_kind"] == "experimental" and str(r["source"]).startswith("pendiente"):
            raise ValueError(f"Fila {line}: registra en source la referencia al cuaderno o archivo de medición.")
        for k in NUMERIC + (TARGETS if labeled else []):
            try:
                r[k] = float(r[k])
            except (ValueError, TypeError) as exc:
                raise ValueError(f"Fila {line}: {k} debe ser numérico.") from exc
            if not math.isfinite(r[k]):
                raise ValueError(f"Fila {line}: {k} no es finito.")
        if any(not 0 <= r[k] <= 1 for k in COMPOSITION) or not math.isclose(sum(r[k] for k in COMPOSITION), 1, abs_tol=1e-5):
            raise ValueError(f"Fila {line}: fracciones de la matriz deben sumar 1.")
        if min(r["ru_nominal_wt_pct"], r["pt_nominal_wt_pct"]) < 0 or r["ru_nominal_wt_pct"] + r["pt_nominal_wt_pct"] >= 100:
            raise ValueError(f"Fila {line}: cargas nominales Ru/Pt inválidas.")
        if r["anneal_temperature_c"] <= -273.15 or r["anneal_time_h"] < 0 or r["loading_mg_cm2"] <= 0:
            raise ValueError(f"Fila {line}: condiciones físicas inválidas.")
        for k, expected in cfg["protocol"].items():
            if isinstance(expected, (int, float)):
                try:
                    matches = math.isclose(float(r[k]), expected, rel_tol=0, abs_tol=1e-6)
                except (ValueError, TypeError):
                    matches = False
            else:
                matches = r[k] == expected
            if not matches:
                raise ValueError(f"Fila {line}: {k}={r[k]} no coincide con protocolo {expected}.")
            r[k] = expected
        if labeled:
            if r["overpotential_mv"] < 0 or not 0 <= r["faradaic_efficiency_pct"] <= 100 or r["current_retention_pct"] < 0:
                raise ValueError(f"Fila {line}: resultados fuera de rango; eta es magnitud positiva y FE está entre 0 y 100.")
        # La retención puede superar 100 % por activación; no se trunca.
        cost = r.get("estimated_cost_usd_g")
        if cost not in (None, ""):
            cost = float(cost)
            if not math.isfinite(cost) or cost < 0:
                raise ValueError(f"Fila {line}: costo inválido.")
            r["estimated_cost_usd_g"] = cost
        else:
            r["estimated_cost_usd_g"] = ""
        key = fingerprint(r)
        if key in groups_by_features and groups_by_features[key] != r["group_id"]:
            raise ValueError("Descriptores idénticos en grupos diferentes: agrupa las réplicas para evitar fuga.")
        groups_by_features[key] = r["group_id"]
        clean.append(r)
    if len({r["data_kind"] for r in clean}) != 1:
        raise ValueError("No mezclar datos sintéticos y experimentales.")
    return clean


def total_pgm_pct(row):
    added = float(row["ru_nominal_wt_pct"]) + float(row["pt_nominal_wt_pct"])
    # Incluye el Ru que ya está en RuO2, además del Ru/Pt de funcionalización.
    return added + (100 - added) * float(row["matrix_ruo2_fraction"]) * 101.07 / (101.07 + 2 * 15.999)


def design(cfg, n, seed, kind="experimental", prefix="PLAN"):
    if n < 6:
        raise ValueError("Generar al menos 6 candidatos para incluir matrices puras y binarias.")
    rng = np.random.default_rng(seed)
    fractions = rng.dirichlet(np.ones(3), size=n)
    fractions[:6] = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [.5, .5, 0], [.5, 0, .5], [0, .5, .5]])
    # Muestreo estratificado por variable; las fracciones usan un simplex.
    numeric = {k: lo + (hi - lo) * (rng.permutation(n) + rng.random(n)) / n
               for k, (lo, hi) in cfg["design_ranges"].items()}
    rows = []
    for i in range(n):
        composition = np.round(fractions[i], 6)
        composition[-1] = round(1 - composition[0] - composition[1], 6)
        r = dict(zip(COMPOSITION, composition.tolist()))
        r.update({k: round(float(v[i]), 6) for k, v in numeric.items()})
        r.update({k: str(rng.choice(cfg["design_categories"][k])) for k in CATEGORICAL})
        r.update(cfg["protocol"])
        r.update(experiment_id=f"{prefix}-{i+1:04}", group_id=f"{prefix}-G-{i+1:04}",
                 source="SIMULACION_NO_EXPERIMENTAL" if kind == "synthetic" else "pendiente_registrar_cuaderno",
                 data_kind=kind, estimated_cost_usd_g="")
        r.update({k: "" for k in TARGETS})
        rows.append(r)
    return rows


def synthetic_targets(rows, seed):
    """Función ficticia para probar el software. No representa estos materiales."""
    rng = np.random.default_rng(seed)
    labeled = []
    for row in rows:
        r = dict(row)
        ni, ruox, bi = [r[k] for k in COMPOSITION]
        ru, pt = r["ru_nominal_wt_pct"], r["pt_nominal_wt_pct"]
        temp = (r["anneal_temperature_c"] - 350) / 150
        eta = 210 - 33 * np.log1p(ru) - 38 * np.log1p(pt) - 60 * ni * ruox + 55 * bi + 25 * temp**2
        fe = 98.5 - 1.5 * bi - .6 * temp**2
        retention = 99 - 7 * bi - 3 * temp**2 + 1.5 * np.tanh(ru)
        r.update(overpotential_mv=float(max(1, eta + rng.normal(0, 3))),
                 faradaic_efficiency_pct=float(np.clip(fe + rng.normal(0, .25), 0, 100)),
                 current_retention_pct=float(max(0, retention + rng.normal(0, .5))))
        labeled.append(r)
    return labeled
