"""Interfaz: python -m nanoh2 --help."""

import argparse
import json
import sys
from pathlib import Path

from .data import columns, design, load_config, read_csv, synthetic_targets, write_csv
from .workflow import Bundle, new_output, suggest, train, update

DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "config.json"


def main(argv=None):
    parser = argparse.ArgumentParser(description="NanoH2: red neuronal con aprendizaje activo para NiO/RuO2/Bi2O3 + Ru/Pt.")
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init", help="Crear plantilla y diseño inicial sin resultados inventados.")
    init.add_argument("--config", default=str(DEFAULT_CONFIG))
    init.add_argument("--out", default="data")
    init.add_argument("--n", type=int, default=48)
    ds = sub.add_parser("design", help="Generar candidatos sin etiquetas experimentales.")
    ds.add_argument("--config", default=str(DEFAULT_CONFIG))
    ds.add_argument("--out", required=True, help="CSV de salida; debe ser nuevo.")
    ds.add_argument("--n", type=int, default=500)
    ds.add_argument("--seed", type=int, default=2026)
    ds.add_argument("--prefix", default="CAND")
    tr = sub.add_parser("train", help="Entrenar exclusivamente con resultados registrados.")
    tr.add_argument("--config", default=str(DEFAULT_CONFIG))
    tr.add_argument("--data", required=True)
    tr.add_argument("--out", required=True)
    su = sub.add_parser("suggest", help="Seleccionar un lote de candidatos con restricciones.")
    su.add_argument("--model", required=True)
    su.add_argument("--candidates", required=True)
    su.add_argument("--out", required=True)
    su.add_argument("--batch-size", type=int, default=8)
    su.add_argument("--beta", type=float, default=1.0)
    su.add_argument("--diversity", type=float, default=.25)
    up = sub.add_parser("update", help="Agregar mediciones nuevas y reentrenar conservando grupos reservados.")
    up.add_argument("--model", required=True)
    up.add_argument("--results", required=True)
    up.add_argument("--out", required=True)
    demo = sub.add_parser("demo", help="Probar el flujo con datos EXCLUSIVAMENTE sintéticos.")
    demo.add_argument("--config", default=str(DEFAULT_CONFIG))
    demo.add_argument("--out", default="runs/demo")
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            cfg = load_config(args.config)
            rows = design(cfg, args.n, cfg["seed"])
            out = new_output(args.out)
            write_csv(out / "experiments_template.csv", [], columns(cfg))
            write_csv(out / "initial_design.csv", rows, columns(cfg))
            result = {"message": "Plantilla y diseño inicial creados. Resultados vacíos para capturar mediciones.", "out": str(out)}
        elif args.command == "design":
            if Path(args.out).exists():
                raise ValueError("El CSV de salida ya existe; elige otro nombre.")
            cfg = load_config(args.config)
            rows = design(cfg, args.n, args.seed, prefix=args.prefix)
            write_csv(args.out, rows, columns(cfg))
            result = {"candidates": len(rows), "out": args.out}
        elif args.command == "train":
            result = train(read_csv(args.data), load_config(args.config), args.out)
        elif args.command == "suggest":
            result = suggest(Bundle(args.model), read_csv(args.candidates), args.out,
                             args.batch_size, args.beta, args.diversity)
        elif args.command == "update":
            result = update(Bundle(args.model), read_csv(args.results), args.out)
        else:
            cfg = load_config(args.config)
            out = new_output(args.out)
            rows = synthetic_targets(design(cfg, 240, cfg["seed"], "synthetic", "DEMO"), cfg["seed"] + 1)
            write_csv(out / "synthetic_experiments.csv", rows, columns(cfg))
            metrics = train(rows, cfg, out / "cycle_001")
            candidates = design(cfg, 600, cfg["seed"] + 5, "synthetic", "DEMO-CAND")
            write_csv(out / "synthetic_candidates.csv", candidates, columns(cfg))
            suggestions = suggest(Bundle(out / "cycle_001"), candidates, out / "suggestions")
            cycle_002 = None
            if suggestions["recommended"]:
                measurements = synthetic_targets(read_numeric_candidates(out / "suggestions" / "measurement_template.csv", cfg), cfg["seed"] + 9)
                write_csv(out / "synthetic_new_measurements.csv", measurements, columns(cfg))
                cycle_002 = update(Bundle(out / "cycle_001"), measurements, out / "cycle_002")
            result = {"warning": "DEMO SINTETICA: no usar como evidencia de actividad catalítica ni como recomendaciones reales.",
                      "metrics": metrics, "suggestions": suggestions, "updated_metrics": cycle_002, "out": str(out)}
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 0
    except (ValueError, OSError, KeyError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


def read_numeric_candidates(path, cfg):
    from .data import validate
    return validate(read_csv(path), cfg, labeled=False)


if __name__ == "__main__":
    raise SystemExit(main())
