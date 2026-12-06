"""Evitar que una actualización de Python reutilice Tcl/Tk incompatibles."""

import tempfile
import unittest
from pathlib import Path

from ver_modelo import prepare_tk_resources


class TkResourceCacheTests(unittest.TestCase):
    def test_runtime_resource_updates_get_separate_caches(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "python" / "tcl"
            (source / "tcl8.6").mkdir(parents=True)
            (source / "tk8.6").mkdir()
            tcl = source / "tcl8.6" / "init.tcl"
            tk = source / "tk8.6" / "tk.tcl"
            tcl.write_text("package require -exact Tcl 8.6.12", encoding="utf-8")
            tk.write_text("package require -exact Tk 8.6.12", encoding="utf-8")
            first = prepare_tk_resources(source, Path(tmp) / "cache")
            self.assertEqual(first, prepare_tk_resources(source, Path(tmp) / "cache"))
            tcl.write_text("package require -exact Tcl 8.6.15", encoding="utf-8")
            tk.write_text("package require -exact Tk 8.6.15", encoding="utf-8")
            second = prepare_tk_resources(source, Path(tmp) / "cache")
            self.assertNotEqual(first, second)
            self.assertIn("8.6.12", (first / "tcl8.6" / "init.tcl").read_text())
            self.assertIn("8.6.15", (second / "tcl8.6" / "init.tcl").read_text())


if __name__ == "__main__":
    unittest.main()
