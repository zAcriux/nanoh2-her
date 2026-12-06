# Modelo y aprendizaje activo

## Representación y arquitectura

La entrada tiene ocho variables numéricas: tres fracciones de óxido, dos cargas nominales de funcionalización y tres parámetros de preparación/electrodo. Se concatenan con la codificación one-hot de soporte y método. La composición está restringida al simplex, pero el modelo no impone una ley física ni estima una estructura cristalina.

Con una categoría de soporte y otra de método, la arquitectura es **10 → 32 → 16 → 3**. Las capas ocultas usan tanh y la salida es lineal. La arquitectura se configura en `hidden_layers`. El ensemble contiene cinco redes con inicializaciones y remuestreos por grupo distintos.

Se estandarizan las entradas y las tres respuestas utilizando exclusivamente estadísticas de entrenamiento. El MSE de respuestas estandarizadas equilibra las escalas. Cada red usa Adam con decaimiento desacoplado de pesos, gradientes limitados en norma y parada temprana evaluada solo en validación. No se implementa aquí un modelo atomístico, una GNN ni un potencial interatómico.

## Separación de datos y comparación

Se asignan grupos completos a entrenamiento, validación, calibración y prueba. Con 240 grupos se usan 132/36/36/36. Con conjuntos pequeños se reservan al menos los grupos de calibración necesarios para el cuantil solicitado y diez para entrenamiento. Se exigen al menos 30 grupos; el número de filas puede ser mayor por las réplicas.

Las categorías deben tener ejemplos de entrenamiento. Una categoría desconocida en validación, calibración o prueba produce un error; no se inventa un embedding. Para candidatos se registra como exclusión.

El conjunto de prueba se compara con regresión ridge y con un predictor constante basado en la media de entrenamiento. No se ajustan los modelos con las etiquetas de prueba. Los MAE se calculan por fila y, por tanto, los grupos con más réplicas pesan más en esa métrica. La cobertura conjunta se calcula por grupo. Evaluar varias particiones o una validación externa requiere un protocolo científico adicional; no selecciones la semilla por el mejor resultado de prueba.

## Incertidumbre y calibración

La media de las redes es la predicción y su desviación estándar muestral es una medida de desacuerdo. **El desacuerdo no equivale por sí solo a error total, intervalo de confianza ni probabilidad de que el material funcione.**

Se utiliza un piso de escala fijado a partir de entrenamiento. Para cada grupo reservado de calibración se calcula el máximo de `abs(y − media) / max(desviación, piso)` entre todas sus filas y sus tres respuestas. Se toma el estadístico ordenado de rango `ceil((n_grupos + 1) × cobertura)`. Si no existe ese rango, el programa solicita más grupos o menor cobertura. No sustituye el cuantil por un valor finito artificial.

Los intervalos son `media ± cuantil × max(desviación, piso)`, sin truncamiento silencioso a límites físicos. La cobertura nominal conjunta por grupo requiere grupos de calibración y futuros intercambiables, sin dependencia de su selección respecto de esos resultados. No es cobertura condicional para cada composición. El muestreo estratificado del diseño tampoco demuestra por sí mismo intercambiabilidad estadística.

En `update`, la conservación de calibración/prueba permite comparar ciclos, pero las adquisiciones seleccionadas a partir del modelo y sus intervalos pueden romper los supuestos de la garantía conformal al reutilizar calibración. Los intervalos posteriores se deben considerar una herramienta empírica. En una campaña real, reserva mediciones prospectivas nuevas para evaluar cobertura y generalización sin utilizarlas para seleccionar candidatos o reajustar hiperparámetros.

## Selección de experimentos

Primero se excluyen candidatos ya medidos, repetidos, con categorías nuevas, fuera de los rangos numéricos observados o alejados de los datos de entrenamiento. La distancia es euclidiana en el espacio codificado y estandarizado, dividida por la raíz de la dimensión; el umbral es el percentil 95 de distancias de validación al vecino de entrenamiento más cercano. Es una heurística de dominio, no una prueba de validez física ni de incertidumbre fuera de distribución.

Después se aplican las restricciones:

- Límite inferior calibrado de eficiencia farádica ≥ 95 % por defecto.
- Límite inferior calibrado de retención de corriente ≥ 90 % por defecto.
- Contenido total de metales preciosos ≤ el máximo configurado.
- Costo estimado ≤ el máximo, solo si se configura y se aportan costos.

La masa total de metales preciosos cuenta Pt añadido, Ru añadido y Ru en RuO₂, usando su fracción estequiométrica de Ru. Es una estimación nominal de contenido, no una valoración de costos, recuperación o ciclo de vida.

Entre los candidatos que satisfacen los filtros se minimiza `LCB = media_eta − beta × desviación_eta`. Un `beta` mayor favorece explorar candidatos inciertos dentro del dominio. Para formar un lote se añade una penalización por proximidad a candidatos ya seleccionados. Esta es una optimización restringida de una respuesta principal; no se implementa una frontera de Pareto ni una optimización bayesiana completa con garantía de convergencia.

Si ningún candidato pasa, se devuelve un lote vacío con las razones. Puedes adquirir datos de una región nueva mediante un diseño experimental explícito y añadir resultados después; el programa no convierte automáticamente candidatos fuera del dominio en recomendaciones fiables.

## Alcance químico y mejoras futuras

Se modelan relaciones empíricas entre entradas nominales y respuestas. El modelo no presupone que NiO, RuO₂ o Bi₂O₃ permanezcan en su estado inicial bajo polarización, que exista una interfase concreta o que añadir Ru/Pt mejore siempre la actividad. Caracteriza materiales antes y después de HER para interpretar cualquier tendencia.

La evidencia publicada sobre Pt/NiO/Ni y Pt–Ru/RuO₂ orienta la elección de familia de materiales, pero no valida este conjunto ternario ni aporta automáticamente etiquetas para este modelo. Los resultados de fotocatálisis de Pt/Bi₂O₃/RuO₂ corresponden a otro proceso y no se incorporan como datos HER.

Con mediciones suficientes, se puede ampliar la representación con fases cuantificadas, distribución de tamaños, interfases, estados de oxidación y descriptores DFT, distinguiendo siempre qué información existe antes de proponer un experimento. Incorporar esos datos requiere definir una nueva tarea y validar su generalización.
