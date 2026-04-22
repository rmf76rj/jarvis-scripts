# Supply Chain Security Policy — Python Dependencies (Jarvis)

**Versao:** 1.0.0
**Criado:** 2026-04-22 (pos-ataque LiteLLM)
**Escopo:** Deps Python do monorepo `Jarvis-Cockpit` (uv + pyproject.toml) e scripts avulsos em `C:\Jarvis\skills\*`, `C:\Jarvis\runbooks\`, `C:\Jarvis\Jarvis-Cockpit\apps\api\scripts\`.
**Gerenciador de pacotes oficial:** `uv` (Astral). NAO misturar com `pip install` avulso no `.venv` do monorepo.

---

## Contexto

Ataques de supply chain contra pacotes PyPI (typosquat, hijack de mantenedor, release maliciosa) sao vetor crescente. Caso recente: LiteLLM (2026). Jarvis nao usa LiteLLM — confirmado em auditoria 2026-04-22 via `grep litellm pyproject.toml uv.lock` (sem ocorrencias). Porem a stack tem dependencias de alto trust (anthropic, fastapi, sqlalchemy, mcp) e justifica baseline defensiva.

---

## Regra 1 — Pin de deps criticas

Deps criticas (tocam dados, auth, ou rede externa) DEVEM ter constraint de versao explicita em `pyproject.toml`. Lista:

| Pacote | Motivo | Constraint minima aceitavel |
|---|---|---|
| `anthropic` | Chave API, chamadas LLM, exposicao de prompts | `>=0.40.0,<1.0.0` (pin upper bound!) |
| `fastapi` | Servidor HTTP, surface de ataque | `>=0.115.0,<1.0.0` |
| `sqlalchemy` | Acesso ao jarvis.db | `>=2.0.35,<3.0.0` |
| `pydantic` | Validacao de input externo | `>=2.9.0,<3.0.0` |
| `mcp` | Servidor MCP, exposicao local | `>=1.0.0,<2.0.0` |
| `uvicorn` | Servidor HTTP | `>=0.32.0,<1.0.0` |
| `httpx` | Cliente HTTP (chamadas a 3rd parties) | `>=0.28.0,<1.0.0` |

Hoje `pyproject.toml` usa apenas `>=` sem upper bound. **Acao recomendada:** adicionar upper bounds conservadoras (major bump). Protege contra major-version malicioso/breaking.

Deps nao-criticas (ruff, mypy, pytest, python-docx, faster-whisper) podem permanecer com `>=` simples.

---

## Regra 2 — uv.lock commitado

`uv.lock` resolve a arvore completa com hashes. DEVE:

- Estar commitado no git (atualmente SIM — commit `6e74b14`).
- Passar `uv lock --check` antes de cada commit que toca `pyproject.toml`.
- Ser regenerado via `uv lock` (nao editado a mao).

Hash de referencia do `uv.lock` em 2026-04-22: `c7a186207f03087d7e1195bf563f6008285434c93391f90fe2af76a146f16500` (SHA256).

---

## Regra 3 — Auditoria

### Cadencia

- **Semanal (segunda):** rodar `apps/api/scripts/check_deps.py` — parte da rotina Config/maintenance.
- **Pre-commit de sprint (`INV-06`):** incluir no checklist junto com `tsc --noEmit`.
- **Evento gatilho:** qualquer noticia de ataque de supply chain em PyPI — rodar imediatamente.

### Comando

```powershell
cd C:\Jarvis\Jarvis-Cockpit
python apps/api/scripts/check_deps.py
```

Saida OK: exit code 0. Saida com problema: exit code != 0 + relatorio no stdout.

### O que o script verifica

1. `uv lock --check` — lockfile alinhado com pyproject.
2. `pip-audit` — CVEs conhecidos em pacotes instalados.
3. Grep de pacotes criticos sem upper bound em `pyproject.toml` (warning, nao erro).

---

## Regra 4 — Adicionar dependencia nova

Checklist OBRIGATORIO antes de `uv add <pacote>`:

- [ ] Fonte: PyPI oficial. NUNCA instalar de GitHub branch ou URL arbitraria sem revisao.
- [ ] Mantenedor: verificar autor no PyPI. Desconfiar de autor criado ha <30 dias ou com 1 unico pacote.
- [ ] Downloads: >10k/mes minimo para deps criticas. <1k = red flag (salvo casos justificados).
- [ ] Ultima release: <12 meses (abandonware = risco). Se >24 meses, evaluar fork ou alternativa.
- [ ] Licenca: MIT/BSD/Apache-2.0 preferencial. GPL requer revisao (incompativel com uso comercial).
- [ ] Dependencias transitivas: rodar `uv tree` apos adicionar. Se puxar 50+ deps, reavaliar.
- [ ] Typosquat check: conferir o nome duas vezes (ex: `requests` vs `request`, `pyyaml` vs `pyyml`).
- [ ] Rodar `pip-audit` novamente apos instalar.

Registrar a decisao em `decisions` do jarvis.db com categoria `dependency`.

---

## Regra 5 — Mirror offline (wheels/)

Atualmente NAO existe `wheels/` no monorepo. Referencias em docs antigas sao obsoletas.

**Plano futuro (nao e escopo da task 92):** manter `C:\Jarvis\wheels-mirror\` com `.whl` dos pacotes criticos baixados e verificados (hash contra PyPI) para:

- Recovery offline se PyPI estiver comprometido ou inacessivel.
- Reproduzir build em maquina nova sem rede.

Comando de sync (futuro): `uv pip download -r pyproject.toml -d C:\Jarvis\wheels-mirror\`.

---

## Regra 6 — Resposta a incidente

Se noticia de pacote PyPI comprometido surgir:

1. **Parar pipelines automaticos** (scheduler Windows, cron). Previne novas instalacoes.
2. **Verificar instalacao:**
   ```powershell
   cd C:\Jarvis\Jarvis-Cockpit
   uv pip list --format=json | python -c "import json,sys; data=json.load(sys.stdin); [print(p) for p in data if p['name'].lower() in ('NOME_SUSPEITO','NOME_ALT')]"
   ```
3. **Verificar uv.lock:**
   ```powershell
   grep -i "NOME_SUSPEITO" C:\Jarvis\Jarvis-Cockpit\uv.lock
   ```
4. **Se nao aparecer:** sem exposicao direta. Checar deps transitivas com `uv tree | grep NOME`.
5. **Se aparecer:**
   - NAO rodar `uv sync` ainda (poderia reinstalar).
   - Identificar versoes comprometidas (advisory oficial).
   - Rodar `uv remove NOME` + `uv add "NOME>=VERSAO_SEGURA"`.
   - Rotacionar segredos expostos (ANTHROPIC_API_KEY, tokens Google, etc.) — tudo que o processo Python teve acesso.
   - Rodar `pip-audit` de novo.
   - Registrar incidente em `C:\Jarvis\runbooks\INCIDENTS\YYYY-MM-DD-<slug>.md` com timeline, impacto, acoes.
6. **Comunicar:** decisao no jarvis.db categoria `security`, severidade `high`.

---

## Estado atual (baseline 2026-04-22)

- 80 pacotes resolvidos via `uv.lock`.
- `uv lock --check`: PASS.
- `pip-audit`: no known vulnerabilities.
- LiteLLM: NAO instalado (nao ha referencia em pyproject nem uv.lock).
- Deps criticas sem upper bound em pyproject.toml — acao pendente (ver Regra 1).

---

## Referencias

- uv docs: https://docs.astral.sh/uv/
- pip-audit: https://github.com/pypa/pip-audit
- PyPI advisory db: https://github.com/pypa/advisory-database
- Invariantes Jarvis: `C:\Jarvis\INVARIANTS.md`
