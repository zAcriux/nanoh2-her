# NanoH2: modelo y funcionamiento

Reporte técnico para seguimiento posdoctoral. 6 de diciembre de 2026.

Reporte técnico para seguimiento posdoctoral
6 de diciembre de 2026


## Resumen ejecutivo

Se desarrolló un prototipo ejecutable para organizar la exploración de matrices híbridas de NiO, RuO₂ y Bi₂O₃ funcionalizadas con Ru y Pt para la reacción de evolución de hidrógeno (HER). El sistema aprende relaciones entre composición nominal, preparación y desempeño electroquímico, propone candidatos y se actualiza al incorporar mediciones.

La entrega actual demuestra el funcionamiento del software con datos sintéticos. No se han incorporado mediciones de estos materiales ni se ha validado su capacidad predictiva experimental. El avance documentado es una plataforma de trabajo y un flujo reproducible, no el descubrimiento de una formulación óptima.

![Figura 1. Variables nominales de la familia de materiales. Ilustración original del proyecto; no representa fases, interfases o morfologías observadas.](figures/01_materiales.png)

Figura 1. Variables nominales de la familia de materiales. Ilustración original del proyecto; no representa fases, interfases o morfologías observadas.

La aplicación cuenta con interfaz Windows, lanzador que detecta Python y herramientas para entrenar, seleccionar y actualizar. El ciclo de demostración usa cinco redes, evalúa 600 candidatos, selecciona ocho y reentrena con 248 registros. El siguiente paso científico es reunir y validar datos experimentales comparables.


## 1. Objetivo y contexto electroquímico

El objetivo principal es reducir la magnitud del sobrepotencial a una densidad de corriente definida, manteniendo eficiencia farádica y retención de corriente aceptables. Comparar catalizadores requiere un protocolo común; el sobrepotencial a 10 mA/cm² de área geométrica es un descriptor de evaluación utilizado en trabajos de benchmarking de HER. [FN1]

| Parámetro | Configuración inicial |
| --- | --- |
| Reacción y electrolito | HER, KOH 1 M |
| Temperatura de evaluación | 25 °C |
| Corriente de evaluación | |j| = 10 mA/cm², área geométrica |
| Referencia de potencial | Electrodo reversible de hidrógeno (RHE) |
| Compensación iR | 95 %, valor inicial configurable |
| Evaluación de estabilidad | 24 h, cronoamperometría a -0.10 V frente a RHE |
| Respuestas | Sobrepotencial (mV), eficiencia farádica (%), retención (%) |

KOH 1 M, 25 °C, evaluación a 10 mA/cm² y duración de 24 h fueron las condiciones elegidas para iniciar el proyecto. La compensación iR y el potencial fijo de estabilidad son propuestas de configuración: deben ajustarse al protocolo realmente aplicado antes de capturar resultados.

Existen antecedentes de HER alcalina en Pt sobre NiO/Ni y en Pt-Ru/RuO₂; se usan para contextualizar la familia elegida, no como validación del híbrido ternario ni como datos de entrenamiento. [FN2]


## 2. Datos de entrada y definiciones

| Entrada | Convención y rango inicial |
| --- | --- |
| NiO, RuO₂ y Bi₂O₃ | Tres fracciones másicas nominales de la matriz; suman 1 |
| Ru de funcionalización | 0 a 5 % masa del catalizador activo final |
| Pt de funcionalización | 0 a 3 % masa del catalizador activo final |
| Tratamiento térmico | 200 a 500 °C; 1 a 4 h |
| Carga de catalizador | 0.1 a 1.0 mg/cm² de área geométrica |
| Soporte y método | Glassy carbon e impregnación en el diseño inicial |

Son ocho entradas numéricas y dos codificaciones categóricas en la configuración actual. Las fracciones se refieren a la matriz antes de funcionalizar; las cargas de Ru y Pt se expresan respecto de la masa final de catalizador activo, excluyendo sustrato y aglutinante. No se deben mezclar fracciones másicas, atómicas o de precursores.

El contenido de metales preciosos cuenta también el Ru que ya forma parte de RuO₂. Si a es el porcentaje total de Ru y Pt añadidos y x es la fracción de RuO₂ en la matriz, el porcentaje nominal total se calcula como a + (100 - a) × x × 101.07 / 133.068.

La eficiencia farádica se define como 100 × 2F n(H₂) / Q para la misma ventana de cuantificación. La retención es 100 × |j final| / |j inicial| al potencial fijo configurado y puede superar 100 % por activación. No equivale por sí misma a conservación de la fase o de la morfología.

Cada fila conserva un identificador único, grupo experimental, procedencia y tipo de dato. Las réplicas dependientes comparten grupo. Las tres respuestas deben estar medidas para entrenar: no se rellenan resultados ausentes con cero ni con predicciones. Los datos sintéticos y experimentales no se mezclan.


## 3. Flujo de aprendizaje y separación de datos

![Figura 2. Flujo implementado. La medición real y la caracterización requieren trabajo experimental; la demostración reemplaza esa etapa por una función ficticia.](figures/02_ciclo_activo.png)

Figura 2. Flujo implementado. La medición real y la caracterización requieren trabajo experimental; la demostración reemplaza esa etapa por una función ficticia.

Los grupos completos se reservan para entrenamiento, validación, calibración y prueba. La validación determina la parada temprana; la calibración fija la anchura de intervalos y la prueba se usa para evaluar. La estandarización solo utiliza datos de entrenamiento.

![Figura 3. Particiones del demo. Al actualizar se agregan ocho grupos al entrenamiento y se conservan los otros conjuntos.](figures/03_particiones.png)

Figura 3. Particiones del demo. Al actualizar se agregan ocho grupos al entrenamiento y se conservan los otros conjuntos.

El mínimo de 30 grupos es un requisito operativo de este prototipo, no una garantía de precisión. La asignación correcta de grupos depende de la independencia de las mediciones y puede requerir agrupar por espécimen, lote, fuente o laboratorio.


## 4. Red neuronal y entrenamiento

![Figura 4. Arquitectura multisalida de una red. Los cinco miembros tienen inicializaciones y remuestreos por grupo diferentes; la media del ensemble es la predicción.](figures/04_arquitectura.png)

Figura 4. Arquitectura multisalida de una red. Los cinco miembros tienen inicializaciones y remuestreos por grupo diferentes; la media del ensemble es la predicción.

El ensemble busca estimar el desacuerdo entre redes, inspirado en el uso de múltiples modelos para cuantificar incertidumbre. Esta implementación utiliza MSE y bootstrap por grupos; no reproduce el modelo probabilístico completo del artículo de referencia. [FN3]

| Componente | Implementación |
| --- | --- |
| Arquitectura actual | 10 → 32 → 16 → 3; 931 parámetros por red |
| Activaciones | tanh en capas ocultas; salida lineal |
| Ensemble | 5 redes; 4 655 parámetros en total |
| Pérdida y optimizador | MSE de respuestas estandarizadas; Adam con decaimiento desacoplado |
| Tasa, lote y regularización | 0.003; lote de 32; decaimiento de pesos de 0.0001 |
| Parada y reproducibilidad | Máximo 600 épocas, paciencia 60; semilla 42 |

La salida lineal no asegura valores físicamente válidos. La selección excluye medias no físicas. El modelo es tabular y nominal: no estima una red cristalina, una energía DFT ni un mecanismo de reacción.


## 5. Incertidumbre y selección de candidatos

La desviación estándar entre redes mide desacuerdo, no error total. Se calibra utilizando grupos separados: para cada grupo se toma el máximo de |observación - media| / máximo(desviación, piso), sobre sus filas y las tres respuestas. El cuantil usa el rango ceil[(n + 1) × cobertura].

Los intervalos son media ± cuantil × máximo(desviación, piso). La interpretación conformal requiere intercambiabilidad; su cobertura es marginal y no garantiza el acierto de cada composición elegida. La selección adaptativa y la reutilización de calibración en ciclos posteriores pueden romper esa garantía. [FN4]

| Filtro o criterio | Regla aplicada |
| --- | --- |
| Dominio de entrada | Categorías conocidas, rangos observados y distancia a entrenamiento |
| Eficiencia y retención | Límite inferior calibrado ≥ 95 % y ≥ 90 %, respectivamente |
| Metales preciosos | Contenido nominal total ≤ 80 % por defecto; cuenta Ru en RuO₂ |
| Costo | Solo se limita si se aportan costos propios y se configura un máximo |
| Adquisición | Minimizar LCB = media de eta - beta × desviación de eta; beta inicial = 1 |
| Diversidad del lote | Penalizar candidatos cercanos a los ya seleccionados |

Se excluyen candidatos ya medidos y duplicados. Si nadie satisface las restricciones, se entrega un lote vacío con razones; no se relajan los umbrales automáticamente. La distancia al dominio es una heurística, no prueba que una combinación sea sintetizable o estable.

La implementación realiza una optimización restringida de sobrepotencial. No construye una frontera de Pareto ni garantiza convergencia al óptimo global.


## 6. Resultados de la demostración sintética

Se generaron 240 registros ficticios en grupos distintos, sin extraer etiquetas de artículos. La función generadora incorpora tendencias arbitrarias para probar regresión no lineal. No permite concluir si Bi₂O₃, NiO, RuO₂, Ru o Pt mejoran o perjudican la actividad real.

![Figura 5. MAE de la red y de regresión ridge sobre los mismos 36 grupos de prueba. Las unidades y escalas son distintas por respuesta.](figures/05_errores.png)

Figura 5. MAE de la red y de regresión ridge sobre los mismos 36 grupos de prueba. Las unidades y escalas son distintas por respuesta.

| Respuesta | MAE, ciclo 1 | MAE, ciclo 2 | R², ciclo 2 |
| --- | --- | --- | --- |
| Sobrepotencial, mV | 6.952 | 6.641 | 0.914 |
| Eficiencia, p.p. | 0.280 | 0.289 | 0.531 |
| Retención, p.p. | 0.667 | 0.516 | 0.839 |

De 600 candidatos, 514 pasaron los filtros y 86 se excluyeron. Se seleccionaron ocho; sus respuestas se simularon y el sistema se reentrenó con 248 registros. En este ejemplo disminuye el MAE de sobrepotencial y retención, pero aumenta el de eficiencia farádica. Ridge predice la eficiencia mejor que la red en ambos ciclos.


## 7. Diagnóstico de aprendizaje e intervalos

![Figura 6. Valores sintéticos de prueba y predicciones del ciclo 2, con intervalos calibrados. La línea discontinua indica coincidencia ideal; las barras no son errores instrumentales.](figures/06_predicciones.png)

Figura 6. Valores sintéticos de prueba y predicciones del ciclo 2, con intervalos calibrados. La línea discontinua indica coincidencia ideal; las barras no son errores instrumentales.

![Figura 7. Pérdida de validación de los cinco miembros. Cada red conserva los pesos de su mejor época de validación.](figures/07_aprendizaje.png)

Figura 7. Pérdida de validación de los cinco miembros. Cada red conserva los pesos de su mejor época de validación.

La cobertura conjunta observada fue 77.8 % en el ciclo 1 y 100 % en el ciclo 2, frente a un objetivo nominal de 90 %. La anchura media del intervalo de sobrepotencial fue 57.97 y 75.28 mV. Con 36 grupos existe variabilidad de muestreo; la subcobertura inicial y la reutilización adaptativa de calibración impiden presentar estos intervalos como garantía experimental.


## 8. Aplicación Windows y uso cotidiano

![Figura 8. Captura real de la aplicación local después de ejecutar dos ciclos. Todos los resultados que muestra corresponden a la demostración sintética.](figures/08_aplicacion.png)

Figura 8. Captura real de la aplicación local después de ejecutar dos ciclos. Todos los resultados que muestra corresponden a la demostración sintética.

NanoH2.exe es un lanzador que encuentra Python 3.10 o posterior, comprueba NumPy y Tkinter y abre la interfaz sin consola. No incorpora un intérprete independiente ni instala bibliotecas. Se debe conservar junto con los archivos del proyecto. El código del lanzador y el script de compilación están incluidos.

La interfaz actual ejecuta la demostración, repite el ciclo y abre los resultados o la plantilla. El entrenamiento con mediciones reales se realiza con las órdenes train, suggest y update. Por tanto, la interfaz todavía no constituye un gestor completo de campañas experimentales.

| Orden | Función |
| --- | --- |
| init / design | Crear plantilla y candidatos sin respuestas inventadas |
| train | Entrenar con respuestas medidas |
| suggest | Seleccionar candidatos y generar plantilla de medición |
| update | Agregar mediciones y reentrenar preservando conjuntos reservados |


## 9. Validación pendiente y plan experimental

El uso posdoctoral debe comenzar como apoyo a la planeación y al registro. Para sostener una conclusión científica se necesitan datos reales, evaluación prospectiva y caracterización de la fase que existe durante o después de HER. La composición nominal no demuestra la formación de una interfase ni su permanencia bajo polarización.

| Etapa | Evidencia necesaria y criterio de avance |
| --- | --- |
| Estandarizar mediciones | Fijar protocolo, calibrar referencia y cuantificación de H₂, registrar iR y definir el estado inicial de estabilidad. |
| Reunir una campaña inicial | Incluir matrices puras, binarias y ternarias según viabilidad; controles de sustrato y Pt/C externos al modelo; réplicas independientes. |
| Caracterizar y registrar | Conservar XRD, XPS, microscopía, BET/ECSA y análisis de composición cuando proceda, antes y después de HER. Estas variables no son entradas del modelo actual. |
| Validar predicciones | Comparar con ridge y la media; reservar experimentos nuevos no usados para seleccionar candidatos; examinar MAE, sesgo y cobertura por región. |
| Iterar con trazabilidad | Añadir solo mediciones verificadas, conservar modelos previos y registrar propuestas fallidas, costos y restricciones reales de síntesis. |

No existe un número universal de experimentos que haga confiable esta red. Con datos escasos debe preferirse el método que generalice mejor, incluso si es el modelo lineal. Los umbrales de selección deben acordarse con los objetivos de la campaña y los recursos del laboratorio.

Los rendimientos de fotocatálisis de Pt/Bi₂O₃/RuO₂ corresponden a un proceso distinto y no son etiquetas intercambiables con sobrepotenciales electroquímicos. La bibliografía se utiliza como contexto y metodología, no como una base de datos ya incorporada. [FN5]


## 10. Reproducibilidad y entregables

La ejecución de referencia se generó el 6 de diciembre de 2026, con semilla fija, y conserva métricas, particiones, curvas y predicciones de prueba. Las ocho pruebas de código pasaron. Cubren gradientes por diferencias finitas, grupos y réplicas, validación de datos, retención superior a 100 %, cálculo de Ru en RuO₂, cuantil conformal, ciclo de actualización y caché gráfica compatible con actualizaciones de Python.

| Elemento | Registro |
| --- | --- |
| Versión del núcleo | 0.1.0 |
| Python y NumPy | 3.12.16 y 2.3.5 |
| Repositorio privado | zAcriux/nanoh2-her |
| Datos reproducibles | reports/posdoc/evidence; ejecución generada por demo |
| Configuración | config.json |
| Fuente del reporte | scripts/build_postdoc_report.py |
| Captura y figuras | reports/posdoc/figures |

Repositorio: 

https://github.com/zAcriux/nanoh2-her

Para repetir la demostración: python -m nanoh2 demo --out runs/nueva_ejecucion. Para ejecutar las comprobaciones: python -m unittest discover -s tests -v. NumPy es la dependencia del núcleo; el generador del reporte requiere además python-docx, ReportLab y un conversor PDF a PNG.

El hash SHA-256 del conjunto de datos de referencia del primer ciclo es:

La entrega conserva el código fuente, el lanzador, plantillas, documentación y evidencias sintéticas. No incluye credenciales, recursos del entorno de Codex ni la ruta local de Python de la computadora.


## Conclusión técnica

NanoH2 dispone de un flujo funcional y reproducible para entrenamiento, estimación de incertidumbre, selección restringida y actualización. Su valor para la investigación en estos híbridos debe demostrarse mediante una campaña experimental prospectiva. Los resultados actuales verifican software y metodología de trabajo; no establecen actividad catalítica real ni una formulación óptima.


## Referencias científicas

[FN1] Charles C. L. McCrory et al., "Benchmarking Hydrogen Evolving Reaction and Oxygen Evolving Reaction Electrocatalysts for Solar Water Splitting Devices," Journal of the American Chemical Society 137 (2015): 4347-4357, resumen y protocolo de evaluación. [Fuente](https://doi.org/10.1021/ja510442p)

[FN2] Kai Ling Zhou et al., "Platinum Single-Atom Catalyst Coupled with Transition Metal/Metal Oxide Heterostructure for Accelerating Alkaline Hydrogen Evolution Reaction," Nature Communications 12 (2021): 3783, resumen; Yiming Zhu et al., "Facilitating Alkaline Hydrogen Evolution Reaction on the Hetero-Interfaced Ru/RuO2 through Pt Single Atoms Doping," Nature Communications 15 (2024): 1447, resumen. DOI del segundo trabajo: 10.1038/s41467-024-45654-9. [Fuente](https://doi.org/10.1038/s41467-021-24079-8)

[FN3] Balaji Lakshminarayanan, Alexander Pritzel y Charles Blundell, "Simple and Scalable Predictive Uncertainty Estimation Using Deep Ensembles," Advances in Neural Information Processing Systems 30 (2017), resumen y metodología. [Fuente](https://proceedings.neurips.cc/paper/2017/hash/9ef2ed4b7fd2c810847ffa5fa85bce38-Abstract.html)

[FN4] Anastasios N. Angelopoulos y Stephen Bates, "A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification," arXiv:2107.07511, versión 6 (2022), introducción y fundamentos de split conformal. [Fuente](https://arxiv.org/abs/2107.07511)

[FN5] S. H. Hsieh et al., "Synthesis of Pt Doped Bi2O3/RuO2 Photocatalysts for Hydrogen Production from Water Splitting Using Visible Light," Journal of Nanoscience and Nanotechnology 12, no. 7 (2012): 5930-5936, resumen. [Fuente](https://doi.org/10.1166/jnn.2012.6396)
