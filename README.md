# NanoH2: aprendizaje activo para nanomateriales catalíticos

Prototipo ejecutable de una red neuronal para estudiar **matrices híbridas de NiO, RuO₂ y Bi₂O₃ funcionalizadas con Ru y Pt**, orientadas a la reacción de evolución de hidrógeno (HER) por electrólisis. Incluye una plantilla experimental, un diseño inicial de 48 candidatos y un ciclo de entrenamiento → propuesta → medición → actualización.

**Estado:** el software se ha probado con datos sintéticos. No se dispone aún de mediciones de tus materiales y, por tanto, no hay un modelo validado para predecir su actividad real. Las fórmulas de la simulación son ficticias; sus tendencias no son conclusiones sobre NiO, RuO₂, Bi₂O₃, Ru o Pt.

## Reporte posdoctoral ilustrado

El [reporte en PDF](reports/posdoc/NanoH2_reporte_posdoctoral.pdf) y la [versión editable en Word](reports/posdoc/NanoH2_reporte_posdoctoral.docx) explican el modelo con ocho figuras originales, una captura real de la aplicación y referencias científicas. También está disponible [como texto con imágenes](reports/posdoc/NanoH2_reporte_posdoctoral.md), junto con las evidencias numéricas de la demostración reproducida el 6 de diciembre de 2026.

Repositorio del proyecto: [zAcriux/nanoh2-her](https://github.com/zAcriux/nanoh2-her), privado.

## Comenzar en este equipo

Puedes abrir **`NanoH2.exe` con doble clic**. El lanzador encuentra Python automáticamente, comprueba NumPy y Tkinter y abre la ventana de demostración sin una consola. En este equipo reutiliza el Python ya disponible; no instala software ni modifica PATH o el registro.

Si usas el paquete Windows, extrae primero todo el ZIP y conserva `NanoH2.exe` junto a sus archivos. El ejecutable es un lanzador y necesita un Python compatible con las bibliotecas; no incluye un intérprete independiente. Consulta `docs/EJECUTABLE.md` para detalles y reconstrucción.

Desde esta carpeta en PowerShell:

```powershell
# Ejecutar una demostración completa; usa una carpeta nueva en cada ejecución.
.\ejecutar.ps1 demo --out runs/mi_demo

# Crear otra campaña experimental, con resultados vacíos.
.\ejecutar.ps1 init --out data/nueva_campana --n 48
```

El lanzador usa Python instalado o el Python disponible en el entorno de Codex. En otro equipo se necesita Python 3.10 o posterior y NumPy:

```powershell
python -m pip install -r requirements.txt
python -m nanoh2 --help
```

La única dependencia de ejecución es NumPy. Las redes y su optimizador están implementados en Python/NumPy; no se requiere GPU. No se instalaron programas ni bibliotecas adicionales en este equipo.

## Archivos para empezar

- `data/experiments_template.csv`: encabezados para registrar experimentos propios.
- `data/initial_design.csv`: 48 combinaciones propuestas sin resultados; es un espacio de exploración numérico que debe adaptarse a la síntesis que realizas.
- `config.json`: condiciones electroquímicas, rangos de diseño y restricciones.
- `docs/DATOS.md`: unidades, definiciones y forma de capturar réplicas.
- `docs/METODO.md`: arquitectura, incertidumbre, selección y límites científicos.
- `runs/demo_validada/`: demostración sintética con dos ciclos y pesos guardados, si se conserva la salida entregada.

Los CSV usan coma como separador y punto decimal. No rellenes resultados no medidos con cero. Para entrenar se requieren las tres respuestas medidas en cada fila. No se imputan resultados ni se utilizan predicciones como etiquetas.

## Condiciones iniciales y objetivo

Se utilizan las condiciones acordadas: **HER, KOH 1 M, 25 °C, sobrepotencial a |j| = 10 mA/cm² y estabilidad de 24 h**.

Para que el protocolo quede definido, la configuración también propone área geométrica, referencia RHE, compensación iR del 95 % y cronoamperometría a −0.10 V frente a RHE. **Estos detalles adicionales son valores de configuración, no condiciones experimentales verificadas ni resultados optimizados.** Cámbialos antes de capturar mediciones si tu protocolo usa otros valores. La retención a potencial fijo no se puede sustituir por estabilidad a corriente fija; en ese caso habría que cambiar la respuesta del modelo.

La red predice:

| Respuesta | Unidad y significado | Preferencia |
|---|---|---|
| `overpotential_mv` | Magnitud del sobrepotencial a la corriente de evaluación | Menor |
| `faradaic_efficiency_pct` | Eficiencia farádica medida para H₂ | Al menos 95 % por defecto |
| `current_retention_pct` | 100 × |j(24 h)| / |j(inicial)| al mismo potencial | Al menos 90 % por defecto |

La selección minimiza sobrepotencial con restricciones de eficiencia, retención y contenido de metales preciosos. El costo puede limitarse si introduces estimaciones propias; no se incorporaron precios de mercado. Los umbrales son editables y no se relajan automáticamente cuando faltan candidatos viables.

## Entrenar con tus resultados

1. Adapta el protocolo y los rangos de `config.json` a tu equipo y ruta de síntesis. Si lo cambias, genera una plantilla nueva para copiar el protocolo correcto.
2. Completa una copia de la plantilla con mediciones y referencias al cuaderno. Mantén las réplicas y muestras relacionadas dentro del mismo `group_id`.
3. Entrena cuando cuentes con al menos 30 grupos independientes. Este mínimo permite ejecutar las particiones y la calibración; **no es un tamaño de muestra que garantice utilidad científica**. Con pocos datos, revisa especialmente la comparación con el modelo lineal y los intervalos.

```powershell
.\ejecutar.ps1 train --data data/experiments.csv --out runs/ciclo_001
.\ejecutar.ps1 design --n 1000 --seed 2026 --prefix CAND01 --out data/candidates_01.csv
.\ejecutar.ps1 suggest --model runs/ciclo_001 --candidates data/candidates_01.csv --batch-size 8 --out runs/propuestas_001
```

`recommended.csv` contiene el lote propuesto, `ranked.csv` los candidatos que pasan los filtros y `excluded.csv` explica las exclusiones. `measurement_template.csv` contiene el lote con las columnas de resultados vacías para registrar mediciones. Si no hay candidatos viables, los archivos se generan con encabezados y se informa la causa.

## Incorporar nuevas mediciones: el ciclo de autoaprendizaje

Realiza los experimentos seleccionados, completa los tres resultados y la procedencia en una copia de `measurement_template.csv` y guarda, por ejemplo, `data/new_results_01.csv`.

```powershell
.\ejecutar.ps1 update --model runs/ciclo_001 --results data/new_results_01.csv --out runs/ciclo_002
.\ejecutar.ps1 suggest --model runs/ciclo_002 --candidates data/candidates_01.csv --batch-size 8 --out runs/propuestas_002
```

`update` incorpora las mediciones y vuelve a entrenar todas las redes. Conserva los grupos reservados de validación, calibración y prueba; los grupos nuevos ingresan a entrenamiento. No modifica ni elimina el modelo anterior. Se excluyen de las propuestas los experimentos que ya están registrados y los candidatos con descriptores idénticos a mediciones existentes.

Aquí, **autoaprendizaje significa aprendizaje activo con realimentación experimental**. No significa que la red descubra propiedades sin mediciones, controle equipos o ejecute síntesis. Las propuestas tampoco demuestran que una fase o interfase sea sintetizable o estable en condiciones HER.

## Cómo revisar una ejecución

Cada carpeta de modelo contiene `metrics.json`, predicciones del conjunto de prueba, curvas de validación, particiones por grupo, una copia de los datos y pesos en NPZ cargados sin pickle. Los resultados incluyen MAE, RMSE y R² por respuesta, comparación con regresión ridge y con la media de entrenamiento, cobertura observada e intervalos. Una red más compleja no es automáticamente mejor que el baseline.

La incertidumbre del ensemble se calibra con grupos separados de entrenamiento. La cobertura nominal del 90 % es marginal y depende de supuestos de intercambiabilidad; no garantiza el acierto de cada propuesta seleccionada. La selección adaptativa y la reutilización de la calibración en ciclos posteriores pueden invalidar esa garantía. Una campaña real debe añadir evaluaciones prospectivas independientes.

Para comprobar el código:

```powershell
python -m unittest discover -s tests -v
```

## Base científica

La selección de descriptores y el flujo son decisiones de diseño de este prototipo, no una reproducción entrenada de los siguientes estudios. No se extrajeron datos de artículos para entrenar.

- [McCrory et al., benchmarking de HER y OER, JACS (2015)](https://pubmed.ncbi.nlm.nih.gov/25668483/): comparación de actividad, estabilidad y área bajo un protocolo común.
- [Zhou et al., Pt de átomo aislado sobre NiO/Ni, Nature Communications (2021)](https://www.nature.com/articles/s41467-021-24079-8): antecedente experimental de un sistema relacionado con Pt/NiO en HER alcalina; no demuestra el comportamiento del híbrido ternario propuesto.
- [Zhu et al., Pt–Ru/RuO₂, Nature Communications (2024)](https://www.nature.com/articles/s41467-024-45654-9): antecedente de interfaces con Ru/RuO₂ funcionalizadas con Pt en HER alcalina.
- [Synthesis of Pt doped Bi₂O₃/RuO₂ photocatalysts (2012)](https://pubmed.ncbi.nlm.nih.gov/22966683/): trata de fotocatálisis; esos rendimientos no son etiquetas intercambiables con sobrepotenciales de HER electroquímica.
- [Lakshminarayanan et al., Deep Ensembles, NeurIPS (2017)](https://proceedings.neurips.cc/paper/2017/hash/9ef2ed4b7fd2c810847ffa5fa85bce38-Abstract.html): fundamento general para usar múltiples redes al estimar incertidumbre. Aquí se usa bootstrap por grupos y MSE, sin reproducir su modelo probabilístico completo.
- [Angelopoulos y Bates, introducción a predicción conformal](https://arxiv.org/abs/2107.07511): fundamento para intervalos calibrados y sus supuestos.
