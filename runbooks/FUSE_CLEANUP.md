# FUSE Cleanup Runbook

**Tasks relacionadas:** #238, #264 (higiene pontual), #269 (fix estrutural — este runbook)

## Contexto

Arquivos `.fuse_hidden*` aparecem periodicamente em `C:\Jarvis\data\` (e outras pastas sob `C:\Jarvis\`). Apesar do nome (FUSE = Filesystem in USErspace), no Windows esses arquivos vem de **Google Drive for Desktop** e outros syncs virtuais que emulam semantica FUSE.

**Causa raiz:** quando um arquivo esta aberto/lockado e o usuario (ou um processo) o deleta, o filesystem nao consegue remover imediatamente. Cria um "shadow file" com nome `.fuse_hidden<hex><hex>` e marca pra delecao quando o handle for liberado. Se o handle nunca for liberado limpo (crash, lock persistente, sync concorrente), o shadow file fica orfao indefinidamente.

**Impacto:** baixo — apenas ruido no filesystem e ocupacao marginal de disco. Sem risco funcional. Justifica higiene, nao urgencia.

## Diagnostico

Listar arquivos atuais:

```powershell
Get-ChildItem -Path C:\Jarvis -Recurse -Force -Filter ".fuse_hidden*" |
    Select-Object FullName, Length, LastWriteTime
```

Historico do scan inicial (2026-04-22):
- 3 arquivos em `C:\Jarvis\data\db_backups\`
- Cada um ~32 KB
- Todos datam de 10/04/2026 (12 dias de idade) — provavelmente do ciclo de backup daquele dia

## Fix estrutural

Script: `apps/api/scripts/cleanup_fuse_hidden.ps1`

### Seguranca embutida

1. So casa o padrao literal `.fuse_hidden*`
2. So deleta arquivos com `LastWriteTime > 1h` (evita race com arquivo em uso)
3. Bloqueia delecao se extensao for `.db`, `.sqlite`, `.sqlite3`
4. Log completo em `C:\Jarvis\logs\fuse_cleanup_YYYY-MM-DD.log`
5. Modo `-DryRun` para auditoria sem efeito

### Uso manual

```powershell
# Dry-run (so lista)
powershell -ExecutionPolicy Bypass -File C:\Jarvis\Jarvis-Cockpit\apps\api\scripts\cleanup_fuse_hidden.ps1 -DryRun

# Real run (default: deleta arquivos com mais de 1h)
powershell -ExecutionPolicy Bypass -File C:\Jarvis\Jarvis-Cockpit\apps\api\scripts\cleanup_fuse_hidden.ps1

# Conservador (so deleta >24h)
powershell -ExecutionPolicy Bypass -File C:\Jarvis\Jarvis-Cockpit\apps\api\scripts\cleanup_fuse_hidden.ps1 -MinAgeHours 24
```

### Agendamento (opcional)

Rodar diariamente as 01:55 (antes do backup 02:00):

```powershell
schtasks /Create /TN "JarvisFuseCleanup" /SC DAILY /ST 01:55 `
    /TR "powershell.exe -ExecutionPolicy Bypass -File C:\Jarvis\Jarvis-Cockpit\apps\api\scripts\cleanup_fuse_hidden.ps1"
```

Para remover:

```powershell
schtasks /Delete /TN "JarvisFuseCleanup" /F
```

## Checklist de health

- [ ] Rodar `-DryRun` mensalmente
- [ ] Se contagem > 20 arquivos em `data\db_backups\`, investigar o `backup_runner.py` (pode estar deletando com handle aberto)
- [ ] Se aparecer `.fuse_hidden*` proximo ao `jarvis.db` (nao em `db_backups`), investigar urgente — pode indicar corrupcao do WAL

## Fora de escopo

- Nao limpa `.tmp`, `~$*`, ou outros lockfiles — so `.fuse_hidden*`
- Nao toca em arquivos fora de `C:\Jarvis\` (a menos que `-Root` seja passado)
- Nao modifica configs do Google Drive / OneDrive
