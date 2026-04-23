# Gera o .exe do Windows. Rodar numa máquina Windows com Python 3.10+ instalado.
# Uso: abra o PowerShell, navegue até a pasta do projeto e execute:
#   .\build_windows.ps1

$ErrorActionPreference = "Stop"

if (-not (Test-Path .venv)) {
    python -m venv .venv
    .venv\Scripts\pip install --upgrade pip pyinstaller
}

if (Test-Path build) { Remove-Item -Recurse -Force build }
if (Test-Path dist) { Remove-Item -Recurse -Force dist }

.venv\Scripts\pyinstaller `
    --noconfirm `
    --windowed `
    --onefile `
    --name "Inventario TI" `
    app.py

Write-Host ""
Write-Host "[OK] Executavel gerado em: dist\Inventario TI.exe"
Write-Host "     Distribua esse arquivo unico para os usuarios Windows."
