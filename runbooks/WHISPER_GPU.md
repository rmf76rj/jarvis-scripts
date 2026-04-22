# Whisper GPU Setup — faster-whisper CUDA

**Task origem:** #521 (Sprint Dev Onda 2, Fase 2.3)
**Escopo:** acelerar transcricao de audio 5-10x usando GPU NVIDIA.

## Estado atual (2026-04-22)

### GPU detectada

```
GPU: NVIDIA GeForce RTX 4050 Laptop GPU
VRAM: 6141 MiB (6 GB)
Driver: 595.97
CUDA runtime reportado pelo driver: 13.2
```

### Resultado dos testes

| Check | Status | Nota |
|---|---|---|
| `nvidia-smi` | OK | GPU visivel, driver instalado |
| `nvcc --version` | FAIL | CUDA toolkit nao instalado (apenas driver) |
| `torch.cuda.is_available()` | FAIL | torch nao instalado no env Python |
| `ctranslate2.get_cuda_device_count()` | **OK = 1** | CTranslate2 ja ve a GPU |
| `WhisperModel(..., device="cuda")` load | **OK** | Modelo medium carregou em cuda/float16 em 1.5s |
| `model.transcribe(...)` em GPU | **FAIL** | `RuntimeError: Library cublas64_12.dll is not found or cannot be loaded` |

**Conclusao:** a GPU esta reconhecida e o modelo carrega em VRAM, mas a
transcricao efetiva precisa de `cublas64_12.dll` (e provavelmente cuDNN 9.x).
**Falta apenas runtime libraries** — nao precisa CUDA toolkit completo.

**Setup minimo necessario (opcao leve, SEM admin):**

```powershell
pip install nvidia-cublas-cu12 nvidia-cudnn-cu12
```

Esses dois pacotes instalam as DLLs necessarias no site-packages do Python
(~500 MB total). **Nao executado automaticamente** — pode alterar outros
projetos Python compartilhando o mesmo env. Rodrigo decide.

Depois de instalar, re-validar com:

```powershell
python -c "from faster_whisper import WhisperModel; m = WhisperModel('C:/Jarvis/models/faster-whisper-medium', device='cuda', compute_type='float16'); segs, _ = m.transcribe('C:/Jarvis/intel/audio/archive/2026-03-31_pos-reuniao-giovanni.m4a', language='pt', beam_size=1, clip_timestamps='0,30'); print(next(iter(segs)).text)"
```

Se printar texto transcrito, GPU esta 100% operacional.

## Script ja preparado

`C:\Jarvis\skills\jarvis-audio-intel\scripts\transcribe.py` ja possui detecao
automatica de dispositivo via `detect_device()`:

```python
def detect_device():
    """Detecta o melhor dispositivo disponivel: cuda > cpu."""
    try:
        import torch
        if torch.cuda.is_available():
            return 'cuda', 'float16'
    except ImportError:
        pass
    try:
        import ctranslate2
        if ctranslate2.get_cuda_device_count() > 0:
            return 'cuda', 'float16'
    except Exception:
        pass
    return 'cpu', 'int8'
```

Esse fallback via ctranslate2 **deve pegar a GPU hoje**, sem precisar instalar
nada.

### Endpoint API (`apps/api/app/routers/intel.py`)

O endpoint `POST /api/intel/audio` usa uma instancia **hardcoded em CPU**:

```python
_model = WhisperModel(str(settings.WHISPER_MODEL_PATH), device="cpu", compute_type="int8")
```

**Acao pendente (caso Rodrigo queira acelerar tambem o endpoint):** aplicar a
mesma logica de `detect_device()` no `_get_whisper_model()` do `intel.py`.
Nao aplicado automaticamente porque muda comportamento de producao — Rodrigo
decide se aceita o risco de float16 na GPU para o pipeline da API. Ver secao
"Como aplicar no endpoint API" abaixo.

## Proximos passos (ordem recomendada)

### 1. Validar que faster-whisper pega a GPU (SEM instalar nada)

```powershell
cd C:\Jarvis\skills\jarvis-audio-intel\scripts

# Criar um audio de teste curto (5s de silencio) se nao tiver algum em intel/audio/
# ou usar um arquivo .m4a existente da pasta inBox.

# Rodar transcricao e observar stderr — deve printar "GPU detectada via CTranslate2"
python transcribe.py "C:\Jarvis\intel\audio\<arquivo_teste>.m4a" --model medium
```

**Esperado no stderr:**
```
GPU detectada via CTranslate2.
Carregando modelo em cuda (float16)...
```

**Se der erro tipo "Library cublas64_12.dll not found" ou similar:**
- CUDA runtime DLL ausente. Precisa instalar **cuDNN 9.x** e/ou **CUDA toolkit
  runtime libraries**. Ver secao 3 abaixo.

**Se carregar e transcrever em GPU:** pronto, Task #521 esta feita. So
documentar performance (secao 4).

### 2. Benchmarking (depois que funcionar)

Pegar um audio de ~5 minutos e rodar 2x:

```powershell
# CPU forcado (baseline)
$env:CT2_FORCE_CPU = "1"
Measure-Command { python transcribe.py audio.m4a --model medium }
Remove-Item Env:CT2_FORCE_CPU

# GPU
Measure-Command { python transcribe.py audio.m4a --model medium }
```

Esperado: GPU 5-10x mais rapido que CPU. Documentar numeros abaixo.

### 3. Se faltar CUDA DLLs

faster-whisper via CTranslate2 geralmente precisa:
- `cublas64_*.dll`
- `cudnn_*.dll`

Caminhos tipicos:
- CUDA Toolkit: `C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.x\bin`
- cuDNN: extraido manualmente da NVIDIA

**Instalacao (Rodrigo faz manualmente — NAO automatizar, 5GB + admin):**

1. Download CUDA Toolkit 12.x:
   https://developer.nvidia.com/cuda-downloads
   (escolher Windows x86_64, exe [local])
2. Download cuDNN 9.x:
   https://developer.nvidia.com/cudnn
   (precisa conta NVIDIA Developer gratuita)
3. Copiar DLLs do cuDNN para o diretorio `bin/` do CUDA toolkit
4. Adicionar `...\CUDA\v12.x\bin` ao PATH do sistema
5. Reiniciar terminal, validar `nvcc --version`

Alternativa mais leve: instalar **somente** o pacote pypi com binarios
embutidos:
```powershell
pip install ctranslate2 nvidia-cublas-cu12 nvidia-cudnn-cu12
```
(Pode resolver sem precisar do toolkit completo.)

### 4. Performance registrada

Preencher depois do benchmark real:

| Audio | Modelo | CPU time | GPU time | Speedup |
|---|---|---|---|---|
| 5 min (m4a) | medium | TBD | TBD | TBD |
| 30 min (mp3) | large-v3 | TBD | TBD | TBD |

## Como aplicar no endpoint API (opcional)

Se Rodrigo quiser que `POST /api/intel/audio` (Vision OS UI) tambem rode em
GPU, editar `apps/api/app/routers/intel.py`:

```python
def _get_whisper_model():
    global _model
    if _model is None:
        if not settings.WHISPER_MODEL_PATH:
            raise HTTPException(500, "Whisper model not configured")
        from faster_whisper import WhisperModel  # type: ignore

        # Auto-detect device (cuda > cpu)
        device = "cpu"
        compute_type = "int8"
        try:
            import ctranslate2
            if ctranslate2.get_cuda_device_count() > 0:
                device = "cuda"
                compute_type = "float16"
        except Exception:
            pass

        logger.info("[whisper] loading model device=%s compute=%s", device, compute_type)
        _model = WhisperModel(
            str(settings.WHISPER_MODEL_PATH),
            device=device,
            compute_type=compute_type,
        )
    return _model
```

**NAO aplicado automaticamente** porque:
1. A API esta rodando em producao agora — mudanca muda comportamento
2. VRAM de 6GB pode ser apertado pra `large-v3` + overhead da API
3. Rodrigo precisa aprovar trade-off (GPU warm-up ~5s vs. CPU sempre pronto)

## Troubleshooting

**"Library cublas64_12.dll not found"**
- Instalar CUDA toolkit 12.x OU `pip install nvidia-cublas-cu12`

**"CUBLAS_STATUS_NOT_INITIALIZED"**
- Drivers desatualizados. Atualizar NVIDIA driver >= 525.

**Whisper insiste em CPU apesar de GPU disponivel**
- Verificar `ctranslate2.get_cuda_device_count()` — se = 0, ctranslate2 nao foi
  buildado com CUDA. Reinstalar: `pip install --force-reinstall ctranslate2`

**Out of memory (OOM) em GPU 6GB**
- Trocar modelo de `large-v3` pra `medium` (economiza ~3GB VRAM)
- Reduzir `beam_size` de 5 pra 1
- Desativar `word_timestamps`

## Referencias

- faster-whisper: https://github.com/SYSTRAN/faster-whisper
- CTranslate2 CUDA: https://opennmt.net/CTranslate2/installation.html
- NVIDIA CUDA Toolkit: https://developer.nvidia.com/cuda-downloads
- cuDNN: https://developer.nvidia.com/cudnn
