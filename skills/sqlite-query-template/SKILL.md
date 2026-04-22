---
name: sqlite-query-template
description: |
  Template de skill Claude Code para consulta a banco SQLite local via CLI Python.
  Padrao extraido do ecossistema Jarvis — serve como ponto de partida para skills de
  leitura de banco proprio. Copie, renomeie, adapte o schema e os comandos.

  Use quando voce quiser criar uma skill que:
  - Consulta um banco SQLite local com operacoes nomeadas (summary, list, detail, etc)
  - Expoe comandos em linguagem natural para o modelo mapear em chamadas CLI
  - Retorna output markdown formatado para consumo direto no chat
---

# sqlite-query-template — Skill de Consulta SQLite

Template minimalista de skill de leitura de banco SQLite.

## Estrutura

```
sqlite-query-template/
├── SKILL.md             # este arquivo — carregado pelo Claude Code
└── scripts/
    └── db_query.py      # CLI Python que executa as queries
```

## Uso

O modelo invoca o script via Bash tool:

```bash
python "<base_dir>/scripts/db_query.py" <operacao> '<json_params>'
```

Operacoes exemplo:

| Pergunta em NL | Operacao | Parametros |
|---|---|---|
| "resume o banco" | `summary` | `{}` |
| "lista os ultimos 10 registros" | `recent` | `{"limit": 10}` |
| "detalhe do id 42" | `detail` | `{"id": 42}` |

## Como adaptar

1. Ajuste `DB_PATH` no topo de `scripts/db_query.py`
2. Substitua as queries dummy pelas suas (schema proprio)
3. Atualize a tabela "operacoes" neste SKILL.md com os comandos do seu dominio
4. Adicione exemplos concretos de perguntas que devem disparar cada operacao

## Convencoes

- Output e markdown (tabelas para listas, secoes para overviews)
- Todo erro e impresso e o script sai com exit != 0
- Encoding UTF-8 explicito via `sys.stdout.reconfigure(encoding='utf-8')`
