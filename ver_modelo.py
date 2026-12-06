"""Ventana local para ejecutar y observar la demostración de NanoH2."""

import os
import hashlib
import queue
import shutil
import sys
import threading
import traceback
import uuid
from pathlib import Path
import tkinter as tk
from tkinter import ttk

from nanoh2.data import columns, design, load_config, read_csv, synthetic_targets, validate, write_csv
from nanoh2.workflow import Bundle, new_output, suggest, train, update

ROOT = Path(__file__).resolve().parent


def prepare_tk_resources(source, cache_root):
    source = Path(source)
    # La caché depende de la instalación y de las versiones de Tcl/Tk.
    # Una actualización de Python no debe reutilizar scripts incompatibles.
    identity = str(source.resolve()).encode("utf-8")
    for filename in ["tcl8.6/init.tcl", "tk8.6/tk.tcl"]:
        identity += (source / filename).read_bytes()
    destination = Path(cache_root) / hashlib.sha256(identity).hexdigest()[:16]
    if not (destination / "tk8.6" / "tk.tcl").exists() or not (destination / "tcl8.6" / "init.tcl").exists():
        shutil.copytree(source, destination, dirs_exist_ok=True)
    return destination


def create_window():
    try:
        return tk.Tk()
    except tk.TclError:
        # Tcl no puede leer sus recursos en algunas instalaciones WindowsApps.
        # Usar una copia local de los recursos incluidos, sin instalar software.
        source = Path(sys.executable).parent / "tcl"
        if not (source / "tcl8.6" / "init.tcl").exists():
            raise
        destination = prepare_tk_resources(source, ROOT / ".runtime" / "tcl")
        os.environ["TCL_LIBRARY"] = str(destination / "tcl8.6")
        os.environ["TK_LIBRARY"] = str(destination / "tk8.6")
        return tk.Tk()


class DemoWindow:
    def __init__(self, window):
        self.window = window
        self.events = queue.Queue()
        self.output = None
        window.title("NanoH2 - Demostracion visible")
        window.geometry("1100x760")
        window.minsize(940, 700)
        style = ttk.Style(window)
        if "vista" in style.theme_names():
            style.theme_use("vista")
        style.configure("TLabel", font=("Segoe UI", 11))
        style.configure("TButton", font=("Segoe UI", 10), padding=7)
        style.configure("Title.TLabel", font=("Segoe UI", 24, "bold"))
        style.configure("Warning.TLabel", foreground="#9a5200", font=("Segoe UI", 11, "bold"))
        style.configure("Treeview", font=("Segoe UI", 11), rowheight=32)
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        content = ttk.Frame(window, padding=24)
        content.pack(fill="both", expand=True)
        ttk.Label(content, text="NanoH2 · Aprendizaje activo", style="Title.TLabel").pack(anchor="w")
        ttk.Label(content, text="Híbridos NiO / RuO₂ / Bi₂O₃ funcionalizados con Ru y Pt · HER").pack(anchor="w", pady=(4, 10))
        ttk.Label(content, text="DEMOSTRACIÓN CON DATOS SINTÉTICOS", style="Warning.TLabel").pack(anchor="w")
        ttk.Label(content, text="Esta ejecución comprueba el programa. Aún no predice el desempeño real de tus materiales.",
                  wraplength=1000).pack(anchor="w", pady=(3, 12))
        self.status = tk.StringVar(value="Preparando ejecución…")
        ttk.Label(content, textvariable=self.status).pack(anchor="w")
        self.progress = ttk.Progressbar(content, maximum=100)
        self.progress.pack(fill="x", pady=(7, 10))
        self.log = tk.Text(content, height=7, font=("Segoe UI", 10), wrap="word", state="disabled",
                           background="#f1f5f9", relief="flat", padx=10, pady=8)
        self.log.pack(fill="x")
        ttk.Label(content, text="Error medio absoluto en el mismo conjunto de prueba", font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(16, 6))
        self.table = ttk.Treeview(content, columns=("response", "before", "after", "unit"), show="headings", height=3)
        for name, title, width in [("response", "Respuesta", 310), ("before", "Ciclo 1", 155),
                                   ("after", "Ciclo 2", 155), ("unit", "Unidad", 200)]:
            self.table.heading(name, text=title)
            self.table.column(name, width=width, anchor="w" if name in ("response", "unit") else "center")
        self.table.pack(fill="x")
        self.details = tk.StringVar(value="Los resultados aparecerán al completar el entrenamiento y la actualización.")
        ttk.Label(content, textvariable=self.details, wraplength=1000).pack(anchor="w", pady=(9, 6))
        actions = ttk.Frame(content)
        actions.pack(fill="x", pady=(10, 8))
        self.run_button = ttk.Button(actions, text="Ejecutar de nuevo", command=self.start)
        self.run_button.pack(side="left")
        self.folder_button = ttk.Button(actions, text="Abrir resultados", state="disabled", command=self.open_results)
        self.folder_button.pack(side="left", padx=10)
        ttk.Button(actions, text="Abrir plantilla experimental", command=lambda: os.startfile(ROOT / "data" / "initial_design.csv")).pack(side="left")
        self.path_text = tk.StringVar(value="")
        ttk.Label(content, textvariable=self.path_text, wraplength=1000, font=("Segoe UI", 9)).pack(anchor="w")
        window.after(100, self.poll)
        window.after(400, self.start)

    def append(self, message):
        self.log.configure(state="normal")
        self.log.insert("end", message + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def start(self):
        self.run_button.configure(state="disabled")
        self.folder_button.configure(state="disabled")
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")
        for item in self.table.get_children():
            self.table.delete(item)
        self.details.set("Ejecutando con datos ficticios; los resultados experimentales siguen vacíos en la plantilla.")
        self.progress["value"] = 0
        self.output = ROOT / "runs" / ("visible_" + uuid.uuid4().hex[:10])
        self.path_text.set("Resultados: " + str(self.output))
        threading.Thread(target=self.worker, args=(self.output,), daemon=True).start()

    def worker(self, output):
        try:
            cfg = load_config(ROOT / "config.json")
            output = new_output(output)
            self.events.put(("stage", 10, "1/4 · Generando 240 registros sintéticos."))
            rows = synthetic_targets(design(cfg, 240, cfg["seed"], "synthetic", "DEMO"), cfg["seed"] + 1)
            write_csv(output / "synthetic_experiments.csv", rows, columns(cfg))
            self.events.put(("stage", 25, "2/4 · Entrenando cinco redes y evaluando el primer ciclo."))
            first = train(rows, cfg, output / "cycle_001")
            self.events.put(("stage", 55, "3/4 · Evaluando 600 candidatos y seleccionando un lote."))
            candidates = design(cfg, 600, cfg["seed"] + 5, "synthetic", "DEMO-CAND")
            write_csv(output / "synthetic_candidates.csv", candidates, columns(cfg))
            suggestions = suggest(Bundle(output / "cycle_001"), candidates, output / "suggestions")
            if not suggestions["recommended"]:
                raise ValueError("No hubo candidatos que satisficieran las restricciones. Revisa suggestions/excluded.csv.")
            self.events.put(("stage", 75, f"4/4 · Simulando {suggestions['recommended']} mediciones nuevas y reentrenando."))
            selected = validate(read_csv(output / "suggestions" / "measurement_template.csv"), cfg, labeled=False)
            measurements = synthetic_targets(selected, cfg["seed"] + 9)
            write_csv(output / "synthetic_new_measurements.csv", measurements, columns(cfg))
            second = update(Bundle(output / "cycle_001"), measurements, output / "cycle_002")
            self.events.put(("done", first, second, suggestions))
        except Exception as exc:
            if output.exists():
                (output / "error.txt").write_text(traceback.format_exc(), encoding="utf-8")
            self.events.put(("error", str(exc)))

    def poll(self):
        try:
            while True:
                event = self.events.get_nowait()
                if event[0] == "stage":
                    self.progress["value"] = event[1]
                    self.status.set(event[2])
                    self.append(event[2])
                elif event[0] == "done":
                    first, second, suggestions = event[1:]
                    self.progress["value"] = 100
                    self.status.set("Ejecución completada correctamente · Dos ciclos de aprendizaje")
                    self.append(f"Completado: {suggestions['candidates']} candidatos, {suggestions['recommended']} seleccionados, {second['rows']} registros tras actualizar.")
                    for key, title, unit in [("overpotential_mv", "Sobrepotencial", "mV"),
                                             ("faradaic_efficiency_pct", "Eficiencia farádica", "puntos porcentuales"),
                                             ("current_retention_pct", "Retención de corriente", "puntos porcentuales")]:
                        self.table.insert("", "end", values=(title, f"{first['neural_ensemble_test'][key]['mae']:.3f}",
                                                             f"{second['neural_ensemble_test'][key]['mae']:.3f}", unit))
                    self.details.set("Un error menor es mejor. En esta simulación mejoran sobrepotencial y retención; la eficiencia no mejora y el modelo lineal la predice mejor. Los intervalos requieren evaluación adicional. Para usar el modelo en tus materiales, completa la plantilla con mediciones reales.")
                    self.run_button.configure(state="normal")
                    self.folder_button.configure(state="normal")
                else:
                    self.status.set("La ejecución no se completó.")
                    self.append("Error: " + event[1])
                    self.run_button.configure(state="normal")
        except queue.Empty:
            pass
        self.window.after(100, self.poll)

    def open_results(self):
        if self.output and self.output.exists():
            os.startfile(self.output)


if __name__ == "__main__":
    try:
        app = create_window()
        DemoWindow(app)
        app.mainloop()
    except Exception:
        (ROOT / "ver_modelo_error.txt").write_text(traceback.format_exc(), encoding="utf-8")
        raise
