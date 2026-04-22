# MCP OAuth Health — Runbook

**Autor:** Arquiteto agent (Onda 1 Dev)
**Data:** 2026-04-22
**Contexto:** Task #417 — Rodrigo relata que MCPs OAuth (Canva, Google Calendar, WordPress, Gmail, Gamma, etc) desconectam com alta frequência. Este doc é o mapa + mitigações. Não é fix.

---

## TL;DR

- Sessão MCP OAuth é gerenciada pelo Cowork/Claude Code. Refresh de token acontece do lado do cliente Anthropic — **o Jarvis (repo/API) não tem controle**.
- Causa provável principal: Cowork reinicia a sessão (restart do app, update, sleep de OS) e não re-negocia o token em background, exigindo clique manual em "Reconnect".
- Mitigação pragmática: **reconexão em massa toda segunda de manhã** (runbook abaixo) + manter Cowork aberto durante sessões longas.

---

## MCPs ativos observados na sessão

O `.mcp.json` do repo registra apenas o **`jarvis-vision-os`** (local stdio, sem OAuth — não expira).

Os demais MCPs (OAuth) são registrados no lado Cowork (Claude Code) e aparecem via `mcp-registry`. Hoje, `list_connectors` retorna `{"connectors":[]}` — indicando que nenhum connector OAuth está conectado **nesta sessão**, mas as ferramentas deferred listadas incluem IDs de servidores remotos (Gmail, GCal, Canva, Gamma, Wix, Netlify, Drive, ICD10, scheduled-tasks, etc).

## Matriz de MCPs OAuth

| MCP                   | Provider       | Auth type        | Token TTL típico | Refresh suportado | Sintoma relatado                               |
|-----------------------|----------------|------------------|------------------|-------------------|------------------------------------------------|
| Gmail                 | Google         | OAuth 2.0        | Access: 1h. Refresh: long-lived (até revogação) | Sim (se refresh_token foi concedido `access_type=offline`) | Desconecta após horas sem uso |
| Google Calendar       | Google         | OAuth 2.0        | Access: 1h. Refresh: long-lived | Sim (mesma chave de Gmail) | Mesmo padrão do Gmail |
| Google Drive          | Google         | OAuth 2.0        | Access: 1h. Refresh: long-lived | Sim | Mesmo padrão |
| Canva                 | Canva          | OAuth 2.0        | Access: 4h (docs). Refresh: 90d rolling | Sim | Cai após restart do Cowork ou período longo sem uso |
| Gamma                 | Gamma          | OAuth 2.0 / API key híbrido | Desconhecido (provável 1h access) | Provável sim | Cai com frequência |
| WordPress             | WP.com/OAuth   | OAuth 2.0        | Access: 2 semanas (WP.com default) / site-dependent | Parcial — depende do host | Cai ao trocar de site ou após inatividade |
| Wix                   | Wix            | OAuth 2.0        | Access: 5min (very short!). Refresh: long | Sim, obrigatório | Expira rapidíssimo se MCP não re-autenticar em background |
| Netlify               | Netlify        | Personal Access Token | Sem expiração (PAT) | N/A (não expira) | Raramente cai — se cair, PAT foi revogado |
| ICD10 (lookup)        | Público/ext    | API key          | N/A              | N/A | Estável |

## Causas prováveis (em ordem de probabilidade)

1. **Restart/crash do Cowork** (update silencioso do app, reinício de Windows, sleep profundo). O refresh_token existe mas o daemon MCP não reidrata — espera clique manual.
2. **Access token expirado + refresh não executado em background.** Típico de Wix (5min) e Gamma.
3. **Revogação remota pelo provedor** quando há muitas sessões paralelas (Google limita a ~50 refresh tokens por client_id/user — tokens antigos são invalidados silenciosamente).
4. **Troca de rede/IP** (Tailscale, VPN do hotel, mudança WiFi) invalida alguns access tokens por segurança.
5. **Escopo OAuth insuficiente** — menos provável; produziria erro 403 e não "desconectado", mas pode disfarçar de desconexão.

## Mitigação pragmática (sem tocar em código externo)

### Ritual segunda de manhã
Reconectar todos os MCPs OAuth antes de começar a semana. Evita interrupção no meio de sprint.
1. Cowork → Settings → MCP / Connectors
2. Para cada conector com status amarelo/vermelho: clicar **Reconnect** ou **Sign in again**
3. Verificar green check em: Gmail, GCal, Drive, Canva, Gamma, WordPress, Wix

### Durante sessão longa
- Manter Cowork aberto (não fechar janela durante sprints)
- Evitar sleep do Windows — setar em Power Options: "no sleep while plugged in"
- Se precisar dormir, rodar `/loop` ou tarefa longa que mantenha o socket ativo é **inútil** para OAuth (refresh não ocorre por tráfego, ocorre no uso)

### Quando um MCP cai no meio da sessão
1. Não perder tempo investigando: clicar Reconnect direto
2. Se o Reconnect falhar 2x: sign out do provider → sign in
3. Se persistir: revogar acesso no painel do provider (myaccount.google.com / Canva settings) + re-autorizar (limpa refresh tokens velhos)

### Preventivo mensal
- Revisar lista de "Apps with access" em cada provider:
  - Google: https://myaccount.google.com/permissions
  - Canva: Settings → Integrations
  - WordPress: users/me/applications
- Revogar entradas duplicadas ("Claude Code" aparecendo 5x) — isso força rotação de refresh tokens e reduz revogação silenciosa do item 3 acima.

## O que o Jarvis pode fazer pra ajudar

**Não muito.** O lado de refresh de token está no cliente Cowork/Anthropic. Mas o Jarvis pode:
- **Notification:** quando detectar chamada MCP falhando com 401/invalid_token, emitir um notification pro Rodrigo sugerindo reconexão. (Depende de `apps/api/app/routers/notifications.py` — já existe infra.)
- **Runbook scheduled-task:** criar task semanal "MCP OAuth sweep — seg 08h" lembrando o ritual acima.

## Anexo — evidências coletadas

- `.mcp.json` local contém apenas `jarvis-vision-os` stdio (sem OAuth)
- `~/.claude/settings.json` vazio (`{}`)
- `mcp__mcp-registry__list_connectors` retornou `{"connectors":[]}` no snapshot desta sessão — consistente com "desconectado por padrão, precisa reconectar"
- Deferred tools na sessão incluem IDs de servidores hospedados: `07bf578c...` (Gmail), `170b11c3...` (Drive), `d059afe8...` (GCal), `6f274814...` (Canva), `82eaf401...` (Gamma), `2fe4bde7...` (Wix), `e545cef8...` (Netlify), `292d70a4...` (ICD10).

## Referências

- Google OAuth refresh: https://developers.google.com/identity/protocols/oauth2#expiration
- Canva Connect API tokens: https://www.canva.dev/docs/connect/authentication/
- Wix OAuth short TTL: https://dev.wix.com/docs/rest/articles/getting-started/authentication
- INVARIANTS.md do Jarvis: C:\Jarvis\INVARIANTS.md
