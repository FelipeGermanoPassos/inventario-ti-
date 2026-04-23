#!/usr/bin/env bash
# Gera o .app do Mac. Rodar a partir do diretório do projeto.
set -euo pipefail

if [[ ! -d .venv ]]; then
  python3 -m venv .venv
  .venv/bin/pip install --upgrade pip pyinstaller
fi

rm -rf build dist

.venv/bin/pyinstaller \
  --noconfirm \
  --windowed \
  --name "Inventario TI" \
  --osx-bundle-identifier com.truebrands.inventarioti \
  app.py

echo ""
echo "✅ App gerado em: dist/Inventario TI.app"
echo "   Compacte (botão direito → Comprimir) e distribua o .zip."
