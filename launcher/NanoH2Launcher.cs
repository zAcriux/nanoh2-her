using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Windows.Forms;
using Microsoft.Win32;

// Lanzador nativo: localiza y verifica Python sin instalar ni cambiar el sistema.
internal static class NanoH2Launcher
{
    private static readonly List<string> Attempts = new List<string>();
    private static readonly HashSet<string> Seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

    [STAThread]
    private static int Main(string[] args)
    {
        bool diagnose = args.Length == 2 && args[0] == "--diagnose";
        string home = AppDomain.CurrentDomain.BaseDirectory;
        string app = File.Exists(Path.Combine(home, "ver_modelo.py")) ? home : Path.Combine(home, "app");
        string script = Path.Combine(app, "ver_modelo.py");
        try
        {
            if (!File.Exists(script) || !File.Exists(Path.Combine(app, "config.json")))
                throw new InvalidOperationException("Mantén NanoH2.exe junto a los archivos de la aplicación. Si descargaste el ZIP, extrae primero toda la carpeta.");
            string python = FindPython(app, home);
            if (python == null)
                throw new InvalidOperationException("No se encontró Python 3.10 o posterior con NumPy y Tkinter. Puedes indicar su ruta en python-runtime.txt, junto a NanoH2.exe. Los intentos de detección se incluyen en el registro.");
            string diagnostics = "NanoH2: detección correcta\r\nPython: " + python + "\r\nAplicación: " + script + "\r\n\r\n" + string.Join("\r\n", Attempts.ToArray());
            if (diagnose)
            {
                File.WriteAllText(Path.GetFullPath(args[1]), diagnostics, Encoding.UTF8);
                return 0;
            }
            string stdout, stderr;
            int exitCode = Execute(python, Quote(script), app, 0, out stdout, out stderr);
            if (exitCode != 0)
                throw new InvalidOperationException("La ventana de NanoH2 no pudo iniciarse o se cerró por un error.\r\n\r\n" + stderr);
            return 0;
        }
        catch (Exception ex)
        {
            string error = ex.Message + "\r\n\r\n" + string.Join("\r\n", Attempts.ToArray());
            string errorPath = diagnose ? Path.GetFullPath(args[1]) : Path.Combine(home, "NanoH2_inicio_error.txt");
            try { File.WriteAllText(errorPath, error, Encoding.UTF8); } catch { }
            if (!diagnose)
            {
                Application.EnableVisualStyles();
                MessageBox.Show(ex.Message + "\r\n\r\nRegistro: " + errorPath, "NanoH2 · Inicio", MessageBoxButtons.OK, MessageBoxIcon.Information);
            }
            return 1;
        }
    }

    private static string FindPython(string app, string home)
    {
        var candidates = new List<string>();
        Add(candidates, Environment.GetEnvironmentVariable("NANOH2_PYTHON"));
        foreach (string folder in new[] { home, app })
        {
            string config = Path.Combine(folder, "python-runtime.txt");
            if (File.Exists(config))
            {
                foreach (string line in File.ReadAllLines(config))
                    if (!string.IsNullOrWhiteSpace(line) && !line.TrimStart().StartsWith("#"))
                    { Add(candidates, Path.IsPathRooted(line.Trim()) ? line.Trim() : Path.Combine(folder, line.Trim())); break; }
            }
            Add(candidates, Path.Combine(folder, ".venv", "Scripts", "python.exe"));
            Add(candidates, Path.Combine(folder, "python", "python.exe"));
        }
        foreach (RegistryHive hive in new[] { RegistryHive.CurrentUser, RegistryHive.LocalMachine })
        foreach (RegistryView view in new[] { RegistryView.Registry64, RegistryView.Registry32 })
        {
            try
            {
                using (RegistryKey root = RegistryKey.OpenBaseKey(hive, view))
                using (RegistryKey core = root.OpenSubKey(@"SOFTWARE\Python\PythonCore"))
                {
                    if (core == null) continue;
                    foreach (string version in core.GetSubKeyNames())
                    using (RegistryKey install = core.OpenSubKey(version + @"\InstallPath"))
                    {
                        if (install == null) continue;
                        Add(candidates, install.GetValue("ExecutablePath") as string);
                        string folder = install.GetValue("") as string;
                        if (!string.IsNullOrWhiteSpace(folder)) Add(candidates, Path.Combine(folder, "python.exe"));
                    }
                }
            }
            catch (Exception) { /* Una ubicación inaccesible no impide probar las demás. */ }
        }
        AddPythonDirectories(candidates, Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs", "Python"), "Python*");
        AddPythonDirectories(candidates, Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), "Python*");
        string pathValue = Environment.GetEnvironmentVariable("PATH") ?? "";
        foreach (string item in pathValue.Split(Path.PathSeparator))
        {
            string folder = item.Trim().Trim('"');
            if (string.IsNullOrWhiteSpace(folder)) continue;
            Add(candidates, Path.Combine(folder, "python.exe"));
            if (folder.IndexOf("CodexPrimaryRuntime", StringComparison.OrdinalIgnoreCase) >= 0)
            {
                try
                {
                    DirectoryInfo parent = new DirectoryInfo(folder);
                    for (int i = 0; i < 3 && parent != null; i++, parent = parent.Parent)
                        Add(candidates, Path.Combine(parent.FullName, "python", "python.exe"));
                }
                catch (Exception) { }
            }
        }
        string windowsApps = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), "WindowsApps");
        try
        {
            string[] packages = Directory.GetDirectories(windowsApps, "OpenAI.CodexPrimaryRuntime*");
            Array.Sort(packages, StringComparer.OrdinalIgnoreCase);
            Array.Reverse(packages);
            foreach (string package in packages) Add(candidates, Path.Combine(package, "dependencies", "python", "python.exe"));
        }
        catch (Exception) { }
        foreach (string candidate in candidates)
        {
            if (TryPython(candidate, app)) return candidate;
        }
        // WindowsApps puede impedir enumerar carpetas aunque el paquete esté instalado.
        // Consultar sus metadatos oficiales, sin elevar privilegios ni cambiar permisos.
        try
        {
            string powershell = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Windows), "System32", "WindowsPowerShell", "v1.0", "powershell.exe");
            string stdout, stderr;
            string query = "Get-AppxPackage -Name 'OpenAI.CodexPrimaryRuntime*' | Select-Object -ExpandProperty InstallLocation";
            int code = Execute(powershell, "-NoProfile -NonInteractive -Command " + Quote(query), app, 25000, out stdout, out stderr);
            if (code == 0)
            {
                string[] locations = stdout.Split(new[] { '\r', '\n' }, StringSplitOptions.RemoveEmptyEntries);
                Array.Sort(locations, StringComparer.OrdinalIgnoreCase);
                Array.Reverse(locations);
                foreach (string location in locations)
                {
                    string candidate = Path.Combine(location.Trim(), "dependencies", "python", "python.exe");
                    if (TryPython(candidate, app)) return candidate;
                }
            }
            else Attempts.Add("Consulta de paquetes no disponible: " + stderr.Trim());
        }
        catch (Exception ex) { Attempts.Add("Consulta de paquetes no disponible: " + ex.Message); }
        return null;
    }

    private static bool TryPython(string candidate, string app)
    {
        if (!File.Exists(candidate) || candidate.IndexOf(@"\Microsoft\WindowsApps\", StringComparison.OrdinalIgnoreCase) >= 0) return false;
        try
        {
            string stdout, stderr;
            string probe = "import sys; assert sys.version_info >= (3,10), 'Se requiere Python 3.10+'; import numpy, tkinter; print(sys.executable); print('NumPy ' + numpy.__version__)";
            int code = Execute(candidate, "-c " + Quote(probe), app, 20000, out stdout, out stderr);
            if (code == 0)
            {
                Attempts.Add("OK: " + candidate + "\r\n" + stdout.Trim());
                return true;
            }
            Attempts.Add("No utilizable: " + candidate + "\r\n" + stderr.Trim());
        }
        catch (Exception ex) { Attempts.Add("No utilizable: " + candidate + " · " + ex.Message); }
        return false;
    }

    private static void Add(List<string> candidates, string value)
    {
        if (string.IsNullOrWhiteSpace(value)) return;
        value = Environment.ExpandEnvironmentVariables(value.Trim().Trim('"'));
        if (Seen.Add(value)) candidates.Add(value);
    }

    private static void AddPythonDirectories(List<string> candidates, string root, string pattern)
    {
        try
        {
            foreach (string folder in Directory.GetDirectories(root, pattern)) Add(candidates, Path.Combine(folder, "python.exe"));
        }
        catch (Exception) { }
    }

    private static string Quote(string text)
    {
        var result = new StringBuilder("\"");
        int slashes = 0;
        foreach (char c in text)
        {
            if (c == '\\') { slashes++; continue; }
            if (c == '"') result.Append('\\', slashes * 2 + 1);
            else result.Append('\\', slashes);
            result.Append(c);
            slashes = 0;
        }
        result.Append('\\', slashes * 2);
        return result.Append('"').ToString();
    }

    private static int Execute(string executable, string arguments, string workingDirectory, int timeout, out string stdout, out string stderr)
    {
        var start = new ProcessStartInfo(executable, arguments);
        start.WorkingDirectory = workingDirectory;
        start.UseShellExecute = false;
        start.CreateNoWindow = true;
        start.RedirectStandardOutput = true;
        start.RedirectStandardError = true;
        using (var process = new Process())
        {
            process.StartInfo = start;
            process.Start();
            var outputTask = process.StandardOutput.ReadToEndAsync();
            var errorTask = process.StandardError.ReadToEndAsync();
            if (timeout > 0 && !process.WaitForExit(timeout))
            {
                process.Kill();
                process.WaitForExit();
                throw new TimeoutException("Python no respondió a la comprobación de inicio.");
            }
            if (timeout == 0) process.WaitForExit();
            stdout = outputTask.Result;
            stderr = errorTask.Result;
            return process.ExitCode;
        }
    }
}
