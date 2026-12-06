"""Pruebas de gradientes, fuga, restricciones y ciclo completo con unittest."""

import copy
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from nanoh2.data import COMPOSITION, TARGETS, columns, design, load_config, synthetic_targets, total_pgm_pct, validate, write_csv
from nanoh2.model import Encoder, conformal_quantile, forward, gradients, initialize, make_splits
from nanoh2.workflow import Bundle, suggest, train, update

ROOT = Path(__file__).resolve().parents[1]


class ScientificIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.cfg = load_config(ROOT / "config.json")
        self.rows = synthetic_targets(design(self.cfg, 60, 10, "synthetic", "TEST"), 11)

    def test_backprop_matches_finite_difference(self):
        rng = np.random.default_rng(123)
        params = initialize([3, 4, 2, 3], rng)
        x, y = rng.normal(size=(5, 3)), rng.normal(size=(5, 3))
        analytic = gradients(params, x, y)
        eps = 1e-6
        for p, g in zip(params, analytic):
            for index in np.ndindex(p.shape):
                original = p[index]
                p[index] = original + eps
                plus = np.mean((forward(params, x)[-1] - y)**2)
                p[index] = original - eps
                minus = np.mean((forward(params, x)[-1] - y)**2)
                p[index] = original
                self.assertAlmostEqual(g[index], (plus - minus) / (2 * eps), places=7)

    def test_replica_groups_never_cross_splits(self):
        replica = dict(self.rows[0], experiment_id="REPLICA")
        splits = make_splits(self.rows + [replica], .9, 42)
        self.assertEqual(len(splits), 60)
        changed = dict(replica, group_id="WRONG")
        with self.assertRaisesRegex(ValueError, "idénticos"):
            validate(self.rows + [changed], self.cfg)
        # La transformación depende únicamente de train.
        subset = [r for r in self.rows if splits[r["group_id"]] == "train"]
        enc = Encoder().fit(subset)
        self.assertAlmostEqual(enc.mean[0], np.mean([r[COMPOSITION[0]] for r in subset]))

    def test_rejects_missing_targets_mixed_protocol_and_synthetic(self):
        for k, value in [("overpotential_mv", ""), ("electrolyte_molar", .5), ("faradaic_efficiency_pct", 105), ("loading_mg_cm2", "nan")]:
            bad = copy.deepcopy(self.rows)
            bad[0][k] = value
            with self.subTest(k=k), self.assertRaises(ValueError):
                validate(bad, self.cfg)
        bad = copy.deepcopy(self.rows)
        bad[0]["data_kind"] = "experimental"
        with self.assertRaisesRegex(ValueError, "mezclar"):
            validate(bad, self.cfg)

    def test_retention_above_100_is_valid(self):
        self.rows[0]["current_retention_pct"] = 110
        self.assertEqual(validate(self.rows, self.cfg)[0]["current_retention_pct"], 110)

    def test_pgm_accounts_for_ru_in_ruo2(self):
        r = dict(self.rows[0], matrix_ruo2_fraction=1, ru_nominal_wt_pct=0, pt_nominal_wt_pct=0)
        self.assertAlmostEqual(total_pgm_pct(r), 100 * 101.07 / 133.068)

    def test_group_conformal_joint_max_and_finite_sample_rank(self):
        groups = np.repeat(np.arange(9), 2)
        y = np.repeat(np.arange(1, 10), 2)[:, None] * np.ones((1, 3))
        q = conformal_quantile(y, np.zeros_like(y), np.ones_like(y), np.ones(3), groups, .9)
        self.assertEqual(q, 9)
        with self.assertRaisesRegex(ValueError, "Faltan grupos"):
            conformal_quantile(y[:4], np.zeros_like(y[:4]), np.ones_like(y[:4]), np.ones(3), groups[:4], .9)

    def test_full_cycle_preserves_holdout_and_rejects_empty_feasible_set(self):
        cfg = copy.deepcopy(self.cfg)
        cfg.update(epochs=12, patience=4, ensemble_size=2, hidden_layers=[8, 4])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            metrics = train(self.rows, cfg, root / "one")
            bundle = Bundle(root / "one")
            mu1 = bundle.predict(self.rows[:3])[0]
            np.testing.assert_allclose(mu1, Bundle(root / "one").predict(self.rows[:3])[0], atol=0, rtol=0)
            self.assertEqual(metrics["rows"], 60)
            # Actualizar con mediciones nuevas agrega solo grupos de train.
            additions = synthetic_targets(design(cfg, 6, 15, "synthetic", "NEW"), 16)
            update(bundle, additions, root / "two")
            later = Bundle(root / "two")
            for g, part in bundle.splits.items():
                self.assertEqual(later.splits[g], part)
            self.assertTrue(all(later.splits[r["group_id"]] == "train" for r in additions))
            with self.assertRaisesRegex(ValueError, "ya registrados"):
                update(later, additions, root / "duplicate")
            holdout = next(r for r in self.rows if bundle.splits[r["group_id"]] == "test")
            with self.assertRaisesRegex(ValueError, "grupos de validación"):
                update(bundle, [dict(holdout, experiment_id="NEW-REPLICA")], root / "leak")
            # Forzar restricción imposible: jamás rellenar el lote con inviables.
            bundle.cfg["constraints"]["min_faradaic_efficiency_pct"] = 1e6
            candidates = design(cfg, 30, 12, "synthetic", "CAND")
            summary = suggest(bundle, candidates, root / "suggest")
            self.assertEqual(summary["recommended"], 0)
            self.assertTrue((root / "suggest" / "excluded.csv").exists())
            bad = copy.deepcopy(candidates)
            for r in bad:
                r["data_kind"] = "experimental"
            with self.assertRaisesRegex(ValueError, "sintético"):
                suggest(bundle, bad, root / "wrong_kind")


if __name__ == "__main__":
    unittest.main()
