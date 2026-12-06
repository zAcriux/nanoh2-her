# Ejecutable Windows de NanoH2

Abre `NanoH2.exe` con doble clic. Si descargaste el ZIP, extrae primero toda la carpeta. La ventana ejecuta la demostración y permanece abierta con sus resultados. No es necesario escribir comandos.

El ejecutable es un lanzador nativo compilado con .NET Framework. Reutiliza Python instalado o disponible en el equipo, comprueba la versión mínima de Python y la importación de NumPy/Tkinter y ejecuta `ver_modelo.py`. No descarga intérpretes, instala bibliotecas, cambia asociaciones de archivos ni modifica el registro o PATH. Necesita que sus archivos acompañantes permanezcan en la carpeta.

## Detección automática

Se prueban estas ubicaciones hasta encontrar un intérprete compatible:

1. Variable opcional `NANOH2_PYTHON`.
2. Ruta indicada en `python-runtime.txt`, que se genera al construir el lanzador en este equipo.
3. Entorno `.venv` o subcarpeta `python` del proyecto.
4. Instalaciones registradas de Python y carpetas habituales de instalación.
5. Intérpretes disponibles en PATH y runtime de Codex, si está disponible.

Si Windows no permite listar la carpeta WindowsApps, el lanzador consulta las ubicaciones de los paquetes de Codex instalados en el perfil del usuario mediante `Get-AppxPackage`. Es una consulta de metadatos de solo lectura; no modifica permisos ni necesita ejecutarse como administrador.

Se omiten los alias de Microsoft Store que no corresponden a un intérprete instalado. Las rutas se pasan directamente a procesos, sin construir comandos de shell. Si no hay un Python compatible se muestra un mensaje en español y se escribe `NanoH2_inicio_error.txt`.

Los recursos gráficos Tcl/Tk incluidos con algunos runtimes de WindowsApps no se cargan desde esa ubicación. La ventana usa entonces una copia local bajo `.runtime/tcl`, separada por instalación y versión de los recursos. Una actualización de Python genera una caché nueva, sin reutilizar scripts incompatibles ni modificar la instalación original.

## Alcance del paquete

El paquete se puede mover como carpeta. En otro equipo necesita Windows con .NET Framework y Python 3.10 o posterior, NumPy y Tkinter. La ruta de Python de este equipo puede no existir en otro; el lanzador continúa buscando otras instalaciones. No se ha probado en otro equipo ni se afirma que funcione sin Python.

Una aplicación con Python y sus bibliotecas incluidos es otra modalidad de distribución. Herramientas como [PyInstaller pueden incorporar el intérprete](https://www.pyinstaller.org/en/stable/operating-mode.html); esta entrega utiliza un lanzador que se vincula al Python disponible, de acuerdo con el flujo solicitado.

## Reconstrucción y comprobación técnica

El código fuente está en `launcher/NanoH2Launcher.cs`. Para construir otro paquete en este equipo:

```powershell
.\scripts\build_launcher.ps1 -PackageName NanoH2_Windows_nueva_version
```

El nombre de paquete debe ser nuevo. El compilador de .NET Framework ya está presente en este equipo. El script crea `NanoH2.exe`, registra la ruta local de Python y genera un ZIP bajo `dist`.

La comprobación de detección sin abrir una ventana es:

```powershell
.\NanoH2.exe --diagnose runs/diagnostico_python.txt
```

Se comprobó la detección con salida correcta en la carpeta del proyecto y en la carpeta del paquete, incluidas rutas con espacios. La apertura gráfica se verifica aparte al ejecutar el archivo normalmente. La demostración sigue usando datos sintéticos; empaquetar el programa no cambia su estado de validación científica.
