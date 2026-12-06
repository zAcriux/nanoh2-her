# Registro experimental

Una fila representa una medición de una preparación bajo el protocolo configurado. Las cargas de funcionalización son **nominales respecto de la masa final del catalizador activo**, excluyendo sustrato y aglutinante. Las fracciones de NiO/RuO₂/Bi₂O₃ se expresan sobre la masa de la matriz de óxidos antes de funcionalizar, y suman 1. Esta convención evita contar dos veces el Ru metálico añadido y el Ru contenido en RuO₂.

Si tus datos están expresados en porcentaje atómico o en masa de precursor, conviértelos de manera consistente antes de entrenar. No son intercambiables con estas fracciones másicas nominales. La especiación y las fases finales requieren caracterización; la composición nominal no las demuestra.

## Identificación y entradas

| Campo | Qué registrar |
|---|---|
| `experiment_id` | Identificador único de la medición. Cada réplica tiene uno distinto. |
| `group_id` | Agrupa réplicas técnicas, mediciones del mismo espécimen y preparaciones dependientes. Para evaluación entre publicaciones o laboratorios, usa el identificador de fuente o laboratorio como grupo cuando corresponda. |
| `source` | Referencia trazable: cuaderno, archivo de instrumentos o DOI y tabla. Sustituir `pendiente_registrar_cuaderno` al medir. |
| `data_kind` | `experimental` para tus mediciones; `synthetic` se reserva para la demostración. |
| `matrix_nio_fraction` | Fracción másica nominal de NiO dentro de la matriz, de 0 a 1. |
| `matrix_ruo2_fraction` | Fracción másica nominal de RuO₂ dentro de la matriz, de 0 a 1. |
| `matrix_bi2o3_fraction` | Fracción másica nominal de Bi₂O₃ dentro de la matriz, de 0 a 1. |
| `ru_nominal_wt_pct` | Ru añadido en la funcionalización, % masa del catalizador activo final; excluye el Ru de RuO₂. |
| `pt_nominal_wt_pct` | Pt añadido, % masa del catalizador activo final. |
| `anneal_temperature_c` | Temperatura nominal de tratamiento térmico, °C. |
| `anneal_time_h` | Tiempo nominal de tratamiento, h. Puede ser cero si no hay tratamiento. |
| `loading_mg_cm2` | Masa del catalizador activo por área geométrica, mg/cm². |
| `support` | Sustrato del electrodo; valor inicial `glassy_carbon`. Usa etiquetas consistentes. |
| `functionalization_method` | Ruta de funcionalización; valor inicial `impregnation`. Añade otras categorías al diseño solo si reúnes ejemplos de entrenamiento. |
| `estimated_cost_usd_g` | Opcional: estimación propia en USD por gramo de catalizador, con una base consistente. Es obligatoria si activas un límite de costo. |

Los métodos y rangos del diseño son valores exploratorios, no una receta validada. Ajusta las propuestas a temperaturas discretas, soportes, compatibilidad de precursores y rutas realmente disponibles antes de medir. Conserva en las entradas los valores nominales que efectivamente utilizaste. Para incorporar atmósfera de tratamiento, orden de deposición, pH de síntesis, ligandos o tratamientos adicionales como variables, amplía `NUMERIC`/`CATEGORICAL`, la validación y el diseño, y entrena una campaña nueva. En esta versión deben permanecer controlados; no se presupone que sus efectos sean despreciables.

Las variables BET, ECSA, tamaño de partícula, XPS, XRD y coordinación local no se usan como entradas en esta versión. Así se puede proponer una preparación sin conocer de antemano caracterizaciones que solo estarán disponibles después de sintetizar. Consérvalas en tu registro de laboratorio para interpretar la estructura y, si hay datos suficientes, desarrollar un segundo modelo que las utilice.

## Protocolo y respuestas

Todas las filas deben coincidir con `protocol` en `config.json`. El programa rechaza mezclas de electrolitos, concentraciones, temperaturas, referencias, corrección iR, densidad/base de corriente, duración y modo/potencial de estabilidad. Usa una campaña separada si cambias esas condiciones. Mantén además constantes o registra fuera del modelo el estado de activación, aglutinante, geometría, agitación, calibración de referencia y método de cuantificación de gas.

| Campo de protocolo | Convención inicial |
|---|---|
| `reaction` | `HER` |
| `electrolyte`, `electrolyte_molar` | `KOH`, 1.0 mol/L |
| `test_temperature_c` | 25.0 °C |
| `current_density_ma_cm2` | Magnitud positiva 10.0 mA/cm²; la corriente HER original puede tener signo negativo. |
| `current_density_basis` | `geometric` |
| `potential_reference` | `RHE`, con calibración/conversión adecuada de la referencia experimental. |
| `ir_compensation_pct` | 95.0; cambiar si tu protocolo no lo utiliza. |
| `stability_duration_h` | 24.0 h |
| `stability_mode` | `chronoamperometry` |
| `stability_potential_v_rhe` | −0.10 V frente a RHE, valor inicial editable. |

`overpotential_mv` es la magnitud positiva del sobrepotencial para alcanzar la densidad de corriente de evaluación. No mezcles sobrepotencial de inicio, η a otras corrientes ni voltaje total de celda.

`faradaic_efficiency_pct` es la eficiencia medida para H₂ en la evaluación a la corriente configurada: 100 × (2 F n_H2) / Q, con cantidades y carga de la misma ventana de recolección de gas. Usa un método de cuantificación de H₂ validado. Si el cálculo da más de 100 %, revisa medición, unidades y calibración en lugar de truncarlo silenciosamente.

`current_retention_pct` es 100 × |j final| / |j inicial| durante la cronoamperometría al potencial configurado, usando una definición uniforme de estado inicial tras acondicionamiento. Puede superar 100 % por activación. El programa permite ese resultado; no lo interpreta automáticamente como estabilidad estructural o conservación de la fase inicial.

No introduzcas pendiente de Tafel, ECSA, sobrepotencial o eficiencia entre las entradas cuando sean resultados de la misma prueba que se pretende predecir. No combines datos DFT, tasas fotocatalíticas y mediciones electroquímicas en estas columnas.

## Campaña inicial

Las 48 propuestas incluyen matrices puras y binarias y combinaciones ternarias; las variables continuas se distribuyen por estratos. No se afirma que 48 sea el número experimental óptimo. Puedes reducir o ampliar el diseño antes de ejecutar una campaña según recursos y restricciones.

Complementa la campaña con blancos de sustrato y referencias conocidas como Pt/C, aplicando el mismo protocolo. Guárdalos como controles externos, porque Pt/C sin matriz de los tres óxidos queda fuera de la representación actual. Incluye réplicas para estimar reproducibilidad. No asignes grupos distintos a réplicas para alcanzar artificialmente el mínimo de entrenamiento.

Si dos filas tienen exactamente los mismos descriptores deben compartir grupo. Si dos mediciones no son independientes aunque sus descriptores difieran, también debes agruparlas. La verificación automática de coincidencias exactas no puede detectar toda la dependencia experimental.
