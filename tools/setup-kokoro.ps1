param([switch]$CpuOnly)

$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$Venv = Join-Path $Root '.run/kokoro-venv'
$Python = Join-Path $Venv 'Scripts/python.exe'
$Requirements = Join-Path $PSScriptRoot $(if ($CpuOnly) { 'requirements-tts-cpu.txt' } else { 'requirements-tts.txt' })

if (-not (Test-Path $Python)) {
    $launcher = Get-Command py.exe -ErrorAction SilentlyContinue
    if (-not $launcher) { throw 'Python 3.11 and the Windows py launcher are required.' }
    & $launcher.Source -3.11 -m venv $Venv
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the Kokoro virtual environment.' }
}

& $Python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'Could not upgrade pip in the Kokoro environment.' }
& $Python -m pip install -r $Requirements
if ($LASTEXITCODE -ne 0) { throw 'Could not install Kokoro dependencies.' }

& $Python -c "import torch, kokoro; print('Kokoro', kokoro.__version__ if hasattr(kokoro, '__version__') else 'ready'); print('CUDA available:', torch.cuda.is_available())"
if ($LASTEXITCODE -ne 0) { throw 'Kokoro or PyTorch could not be imported.' }
Write-Output 'Ready. Run: .run\kokoro-venv\Scripts\python.exe tools\generate-narration.py'
