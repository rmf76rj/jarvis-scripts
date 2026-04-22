# jarvis-scripts

Scripts, runbooks e dashboards publicos do ecossistema **Jarvis** — assistente executivo pessoal construido com Claude Code + SQLite + FastAPI + Next.js.

Este repositorio e uma **area publica** curada: contem apenas material generico, sem dados operacionais, sem configuracoes de frentes especificas, sem credenciais.

A source-of-truth (privada) vive em `C:\Jarvis\` na maquina do autor; conteudo aqui e espelhado atraves do script `sync_scripts_public.ps1` (monorepo `Jarvis-Cockpit`), respeitando uma allowlist explicita.

## Estrutura

```
jarvis-scripts/
├── skills/         # Skills Claude Code reutilizaveis (templates genericos)
├── runbooks/       # Runbooks operacionais sanitizados (seguranca, setup, higiene)
├── dashboards/     # Templates de dashboard HTML estatico — publicados via Netlify
├── netlify.toml    # Config de deploy (publish = dashboards/)
├── LICENSE         # MIT
└── README.md
```

## Uso

### Skills

Cada pasta `skills/<nome>/` contem um `SKILL.md` no formato aceito pelo Claude Code / Cowork. Para usar, copie para `~/.claude/skills/` (ou a pasta equivalente da sua instalacao).

### Runbooks

Documentos markdown operacionais. Servem como checklist / referencia. Nao sao scripts executaveis — leia antes de aplicar.

### Dashboards

HTML estatico puro. O diretorio `dashboards/` e o `publish` do Netlify: qualquer `.html` ali vira uma rota publica apos deploy.

## Deploy

Automatico via Netlify — qualquer push em `main` re-publica. Ver `netlify.toml`.

## Licenca

MIT. Ver `LICENSE`.
