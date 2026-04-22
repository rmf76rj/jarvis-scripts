"""
sqlite-query-template — CLI de consulta a banco SQLite local.

Padrao: `python db_query.py <operacao> '<json_params>'`
Output: markdown no stdout.

Adapte:
  - DB_PATH: caminho do seu banco
  - Bloco de operacoes: substitua por queries do seu schema
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

# --- CONFIG ---------------------------------------------------------------
DB_PATH = Path.home() / "data" / "example.db"  # ajuste para seu banco
# -------------------------------------------------------------------------


def _connect() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise SystemExit(f"banco nao encontrado: {DB_PATH}")
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def op_summary(_: dict) -> str:
    conn = _connect()
    try:
        tables = [
            r["name"]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            )
        ]
        lines = ["# Summary", "", f"- Banco: `{DB_PATH}`", f"- Tabelas: {len(tables)}"]
        for t in tables:
            count = conn.execute(f"SELECT COUNT(*) AS c FROM {t}").fetchone()["c"]
            lines.append(f"  - `{t}`: {count} rows")
        return "\n".join(lines)
    finally:
        conn.close()


def op_recent(params: dict) -> str:
    # exemplo: customize para uma tabela real do seu banco
    limit = int(params.get("limit", 10))
    return f"(stub) listar ultimos {limit} — adapte para sua tabela"


def op_detail(params: dict) -> str:
    rid = params.get("id")
    if rid is None:
        raise SystemExit("parametro 'id' obrigatorio")
    return f"(stub) detalhar id={rid} — adapte para sua tabela"


OPERATIONS = {
    "summary": op_summary,
    "recent": op_recent,
    "detail": op_detail,
}


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]

    if len(argv) < 2:
        print("uso: db_query.py <operacao> [<json_params>]", file=sys.stderr)
        print(f"operacoes: {', '.join(sorted(OPERATIONS))}", file=sys.stderr)
        return 2

    op_name = argv[1]
    params_raw = argv[2] if len(argv) > 2 else "{}"

    try:
        params = json.loads(params_raw)
    except json.JSONDecodeError as e:
        print(f"json invalido: {e}", file=sys.stderr)
        return 2

    fn = OPERATIONS.get(op_name)
    if fn is None:
        print(f"operacao desconhecida: {op_name}", file=sys.stderr)
        return 2

    print(fn(params))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
