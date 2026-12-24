param([string]$Bundle = "examples/clock", [string]$Model = "qwen3:4b")
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$python = if (Test-Path .\.venv\Scripts\python.exe) { '.\.venv\Scripts\python.exe' } else { 'python' }
$target = "out/demo-" + (Get-Date -Format 'yyyyMMdd-HHmmss-fff')
& $python -X utf8 .\run_ollama_cpu_v6.py $Bundle --model $Model --out $target
exit $LASTEXITCODE
