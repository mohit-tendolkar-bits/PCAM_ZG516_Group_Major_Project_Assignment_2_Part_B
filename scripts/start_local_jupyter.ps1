param(
    [string]$PythonExe = ""
)

$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$notebookPath = Join-Path $projectRoot "notebooks\Part_B_IT_Incident_Prompt_Registry_Local_Machine.ipynb"
$venvPath = Join-Path $projectRoot ".venv-local"
$venvPython = Join-Path $venvPath "Scripts\python.exe"

if (-not (Test-Path -LiteralPath $notebookPath)) {
    throw "Local notebook is missing: $notebookPath"
}

if (-not $PythonExe) {
    $launcher = Get-Command py -ErrorAction SilentlyContinue
    if ($launcher) {
        foreach ($version in @("3.12", "3.11", "3.10")) {
            try {
                $candidate = & $launcher.Source "-$version" -c "import sys; print(sys.executable)" 2>$null
                if ($LASTEXITCODE -eq 0 -and $candidate) {
                    $PythonExe = ($candidate | Select-Object -Last 1).Trim()
                    break
                }
            } catch {
                continue
            }
        }
    }
}

if (-not $PythonExe -or -not (Test-Path -LiteralPath $PythonExe)) {
    throw @"
This project requires Python 3.10, 3.11, or 3.12. This computer currently has Python 3.14 and 3.9, which are outside the project's declared range.
Install 64-bit Python 3.12 from https://www.python.org/downloads/ and rerun this script.
"@
}

$baseVersion = & $PythonExe -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
if ($LASTEXITCODE -ne 0 -or $baseVersion -notmatch "^3\.(10|11|12)$") {
    throw "Unsupported Python version '$baseVersion' at '$PythonExe'. Use Python 3.10, 3.11, or 3.12."
}

if (Test-Path -LiteralPath $venvPython) {
    $venvVersion = & $venvPython -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
    if ($LASTEXITCODE -ne 0 -or $venvVersion -ne $baseVersion) {
        throw "The existing .venv-local uses Python $venvVersion, but this run selected Python $baseVersion. Rename .venv-local manually before recreating it."
    }
} else {
    & $PythonExe -m venv $venvPath
    if ($LASTEXITCODE -ne 0) {
        throw "Could not create the local virtual environment at $venvPath."
    }
}

Write-Host "Installing Part B requirements into .venv-local (first run may take a few minutes)..."
& $venvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) {
    throw "Could not upgrade pip in .venv-local."
}
& $venvPython -m pip install -r (Join-Path $projectRoot "requirements.txt")
if ($LASTEXITCODE -ne 0) {
    throw "Could not install requirements. Review the pip output above and resolve it before retrying."
}

$ollama = Get-Command ollama -ErrorAction SilentlyContinue
if ($ollama) {
    Write-Host "Ollama: $($ollama.Source)"
    try {
        $models = Invoke-RestMethod -Uri "http://localhost:11434/api/tags" -TimeoutSec 3
        Write-Host "Local Ollama is responding. Installed model tags:"
        $models.models | ForEach-Object { Write-Host "  $($_.name)" }
    } catch {
        Write-Host "Ollama is installed but not responding at http://localhost:11434. Start Ollama before running B4/B5/B7."
    }
} else {
    Write-Host "Ollama is not installed. Install it locally before running model cells B4/B5/B7."
}

Write-Host "Starting Jupyter on this computer. Open the localhost URL printed below in your browser."
Write-Host "Keep this PowerShell window open; press Ctrl+C to stop the local Jupyter server."
Set-Location -LiteralPath $projectRoot
& $venvPython -m notebook --no-browser --ip=127.0.0.1 --notebook-dir="$projectRoot" $notebookPath
