# Reporte posdoctoral y evidencias

El PDF es la versión lista para compartir y el DOCX permite edición en Word. El archivo Markdown ofrece lectura directa dentro de GitHub.

Las ocho figuras incluyen esquemas originales, resultados del demo y una captura real de la aplicación. No se utilizaron micrografías ficticias. Todos los valores de desempeño proceden de datos sintéticos; no representan actividad catalítica medida de los materiales del proyecto.

La ejecución de referencia se generó con `python -m nanoh2 demo --out runs/reporte_posdoc_20261206`, semilla 42. Se copiaron a `evidence/` métricas, particiones, curvas y predicciones. En la copia de metadatos se sustituyó la ruta local del modelo padre por una referencia relativa. Los archivos de esta carpeta no contienen credenciales ni la ruta local del intérprete de Python.

El generador `scripts/build_postdoc_report.py` usa python-docx, NumPy, ReportLab, las fuentes Arial de Windows y Poppler. Para insertar y verificar notas al pie utiliza los ayudantes del paquete Documents del entorno de Codex. La conversión final se realizó con la API de archivos de Microsoft Word y se inspeccionaron las 11 páginas renderizadas con Poppler. Estos requisitos de generación del reporte son adicionales a NumPy, que es la dependencia del núcleo predictivo.

Se ejecutaron ocho pruebas de código, incluida una regresión para evitar reutilizar recursos Tcl/Tk incompatibles después de actualizar Python. La comprobación del software no reemplaza una validación científica prospectiva.
