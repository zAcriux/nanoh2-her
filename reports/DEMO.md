# Verificación de NanoH2

Fecha: 25 de noviembre de 2026.

**Todos los datos y candidatos de esta demostración son sintéticos.** Este reporte comprueba el funcionamiento del software; no demuestra actividad catalítica, mejoras de materiales ni exactitud para tus experimentos.

## Flujo ejecutado

Se generaron 240 filas sintéticas en 240 grupos. El primer entrenamiento usó 132 grupos para entrenamiento, 36 para validación, 36 para calibración y 36 para prueba. Se cribaron 600 candidatos: 514 pasaron los filtros y 86 se excluyeron. Se seleccionó un lote de ocho, se generaron respuestas ficticias para ese lote y se ejecutó `update`. El segundo ciclo contiene 248 filas y 140 grupos de entrenamiento; los otros tres conjuntos conservan exactamente sus grupos originales.

Los archivos están en `runs/demo_validada/`. El generador ficticio incorpora relaciones arbitrarias elegidas para probar regresión no lineal; no se extrajeron estas relaciones de literatura ni de experimentos.

## Resultados de prueba sobre los mismos 36 grupos

| Respuesta | MAE red, ciclo 1 | MAE ridge, ciclo 1 | MAE red, ciclo 2 | MAE ridge, ciclo 2 |
|---|---:|---:|---:|---:|
| Sobrepotencial, mV | 6.952 | 7.694 | 6.641 | 7.586 |
| Eficiencia farádica, puntos porcentuales | 0.280 | 0.264 | 0.289 | 0.260 |
| Retención de corriente, puntos porcentuales | 0.667 | 0.793 | 0.516 | 0.799 |

En este ejemplo, incorporar mediciones mejora el error de sobrepotencial y retención, pero no el de eficiencia farádica. La regresión ridge obtiene menor error de eficiencia farádica en ambos ciclos. El aprendizaje activo no garantiza mejorar todas las respuestas en cada iteración.

La cobertura conjunta observada por grupo fue 77.8 % en el primer ciclo y 100 % en el segundo, frente a un objetivo nominal del 90 %. Con 36 grupos, estas proporciones tienen variabilidad de muestreo. El primer ciclo requiere examinar la subcobertura; el segundo tampoco demuestra calibración garantizada. Los intervalos de sobrepotencial tienen anchura media de 57.97 mV y 75.28 mV respectivamente. Tras adquisición adaptativa y reutilización de calibración, los intervalos se deben interpretar de forma empírica.

## Pruebas de código

Se ejecutaron siete pruebas con `unittest`; todas pasaron:

- Gradientes de la red frente a diferencias finitas para todos los parámetros de una red pequeña.
- Asignación de réplicas a grupos y prevención de duplicados entre grupos.
- Rechazo de resultados ausentes, protocolos mezclados, valores no finitos y mezcla de datos sintéticos/experimentales.
- Aceptación de retención superior al 100 %.
- Inclusión del Ru de RuO₂ en el contenido de metales preciosos.
- Cuantil conformal con máximo conjunto por grupo y corrección de tamaño finito.
- Ciclo de entrenamiento, guardado/carga, actualización, conservación de particiones, rechazo de mediciones duplicadas y lote vacío ante restricciones inviables.

Entorno de comprobación: Python 3.12 y NumPy, CPU. Las versiones exactas, configuración y hash de datos están en `metadata.json` de cada modelo.

## Para utilizar resultados reales

Completa la plantilla experimental bajo un protocolo consistente y vuelve a entrenar. No utilices pesos sintéticos para seleccionar experimentos reales: el programa rechaza candidatos `experimental` con un modelo `synthetic`. La validación científica exige mediciones prospectivas, caracterización y comparación con controles apropiados.
