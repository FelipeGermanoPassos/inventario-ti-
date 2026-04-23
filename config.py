"""Configuração do aplicativo.

Preencha as três variáveis abaixo com os dados do Supabase antes de gerar
o executável.
"""

# URL do projeto Supabase — ex: https://xxxxxxxxxxxx.supabase.co
SUPABASE_URL = "https://ofslzxuxupeenfbjcxaz.supabase.co"

# Chave anônima pública (anon / public key) do Supabase. É segura para
# embutir no executável — as políticas de RLS do banco controlam o que
# ela pode fazer (neste caso, apenas INSERT, nunca SELECT/UPDATE/DELETE).
SUPABASE_ANON_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9mc2x6eHV4dXBlZW5mYmpjeGF6Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzY4OTUwMjEsImV4cCI6MjA5MjQ3MTAyMX0.WTsAvwaxervroMInP1MLLypLPKOUK0uq_JAOw0lZ4dE"

# Nome da tabela no Supabase.
SUPABASE_TABLE = "ativos_ti"

APP_NAME = "Inventário TI"
APP_VERSION = "1.0.0"
