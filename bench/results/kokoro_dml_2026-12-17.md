# Kokoro: CPU vs DirectML (T-210) — 2026-12-17

Ryzen 5 3600 (6C/12T), RX 6700 XT 12 GB, Kokoro v1.0 fp32 (kokoro-onnx 0.6.1), voce im_nicola.
Venv di prova separato con `onnxruntime-directml` 1.24.4 (il progetto non è stato toccato).
Mediana di 3 sintesi dopo warm-up di tutte le lunghezze; "con LLM" = Ollama in generazione.

| Provider | 5 parole | 10 parole | 20 parole | Note |
|---|---|---|---|---|
| CPU, a riposo | 666 ms | 996 ms | 2324 ms | caricamento 1,3 s |
| CPU, con LLM in generazione | 681 ms | 1042 ms | 2403 ms | nessuna contesa apprezzabile |
| DirectML | — | — | — | errore: `ConvTranspose /encoder/F0.1/pool` "Parametro non corretto" |

DirectML fallisce anche con `ORT_DISABLE_ALL`, `enable_mem_pattern=False` ed esecuzione
sequenziale: il nodo ConvTranspose del decoder F0 non è supportato dal provider DML.
Thread ONNX su CPU (3/6/12, T-209): nessun guadagno.
