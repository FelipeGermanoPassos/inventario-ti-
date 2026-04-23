"""Envia payload coletado ao Supabase via PostgREST."""
from __future__ import annotations

import json
import ssl
import urllib.error
import urllib.request
from typing import Any

from config import SUPABASE_ANON_KEY, SUPABASE_TABLE, SUPABASE_URL


class SendError(Exception):
    pass


def send(payload: dict[str, Any], timeout: int = 30) -> dict[str, Any]:
    if not SUPABASE_URL or not SUPABASE_ANON_KEY:
        raise SendError(
            "Credenciais do Supabase não configuradas em config.py"
        )

    endpoint = f"{SUPABASE_URL.rstrip('/')}/rest/v1/{SUPABASE_TABLE}"
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=body,
        headers={
            "Content-Type": "application/json",
            "apikey": SUPABASE_ANON_KEY,
            "Authorization": f"Bearer {SUPABASE_ANON_KEY}",
            "Prefer": "return=minimal",
        },
        method="POST",
    )
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            return {"ok": True, "status": resp.status}
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        raise SendError(
            f"Erro HTTP {e.code}: {e.reason}" + (f" — {detail}" if detail else "")
        ) from e
    except urllib.error.URLError as e:
        raise SendError(f"Erro de rede: {e.reason}") from e
    except Exception as e:
        raise SendError(f"Erro inesperado: {e}") from e
