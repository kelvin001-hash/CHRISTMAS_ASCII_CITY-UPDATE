Set-Location $PSScriptRoot
$py = if (Get-Command py -ErrorAction SilentlyContinue) { "py" } elseif (Get-Command python -ErrorAction SilentlyContinue) { "python" } else { $null }
if (-not $py) { Write-Host "Python 3 not found. Install from python.org (tick Add to PATH)."; Read-Host "Press Enter"; exit 1 }
$pyargs = if ($py -eq "py") { @("-3") } else { @() }
if (-not (Test-Path ".venv\Scripts\python.exe")) { & $py @pyargs -m venv .venv }
if (-not (Test-Path ".venv\installed.flag")) {
  & .\.venv\Scripts\python.exe -m pip install --quiet --upgrade pip
  & .\.venv\Scripts\python.exe -m pip install --quiet -r requirements.txt
  "ok" | Out-File ".venv\installed.flag"
}
& .\.venv\Scripts\python.exe city_v8.py @args
if ($LASTEXITCODE -ne 0) { Read-Host "The city stopped with an error. Press Enter" }
