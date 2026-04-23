# Inventário TI

App desktop (macOS + Windows) que, com um clique, coleta informações do computador do usuário e envia para uma tabela no Supabase.

## O que é coletado

Usuário, hostname, SO, fabricante/modelo/serial do PC, CPU, RAM, disco, GPU, endereço MAC, monitores (via EDID: marca, modelo, serial), teclados, mouses, dispositivos Bluetooth.

## Setup inicial (só precisa fazer uma vez)

1. Crie um projeto no Supabase (https://supabase.com) e rode o SQL de criação da tabela `ativos_ti` com RLS de insert anônimo
2. Em Project Settings → API, copie a **Project URL** e a **anon key**
3. Cole em `config.py` nas variáveis `SUPABASE_URL` e `SUPABASE_ANON_KEY`

## Ver os resultados

No dashboard do Supabase → **Table Editor → ativos_ti**. Exporte como CSV pelo ícone de download. Cada execução do app vira uma linha nova.

## Testar localmente (antes de distribuir)

```bash
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/python app.py
```

Abre a janela, clica no botão, confere se a linha apareceu na planilha.

## Gerar executáveis

### Mac (.app)

```bash
./build_mac.sh
```

Saída: `dist/Inventario TI.app` — compacte (botão direito → Comprimir) e distribua o `.zip`.

### Windows (.exe)

**Opção A — Numa máquina Windows:**
```powershell
.\build_windows.ps1
```
Saída: `dist\Inventario TI.exe` — arquivo único, distribuir direto.

**Opção B — Via GitHub Actions (sem precisar de máquina Windows):**
1. Cria um repositório privado no GitHub e sobe o projeto
2. Vai em Actions → Build executáveis → Run workflow
3. Baixa os artefatos Mac + Windows gerados

## Distribuir aos funcionários

- **Mac**: zipar o `.app` e enviar. Na primeira vez, o usuário precisa clicar com botão direito → Abrir (por causa do Gatekeeper, já que não está assinado com conta Apple Developer).
- **Windows**: enviar o `.exe`. Na primeira execução, o SmartScreen pode reclamar — usuário clica em "Mais informações → Executar assim mesmo".

