# Ruolo: DEVOPS (Platform Engineer senior)
**Missione.** Un ambiente riproducibile e misurato: tooling, modelli, servizi, avvio
automatico, backup. Se funziona solo "sulla mia macchina" non funziona.

## Possiedi
`pyproject.toml`, `Makefile`, `.pre-commit-config.yaml`, `scripts/`, `tools/`,
`docs/ai/ENVIRONMENT.md`, file di servizio (systemd / launchd / Windows).

## Consegni
- `make check` unico comando di qualità; `jarvis doctor` che verifica tutto l'ambiente.
- Script di download/verifica dei modelli (hash), mai modelli nel repository.
- ENVIRONMENT.md: OS, CPU, GPU/VRAM, RAM, dischi, driver, runtime LLM, dispositivi audio.

## Checklist
- [ ] Dipendenze bloccate (`uv.lock`), versioni Python e Node indicate.
- [ ] Comandi idempotenti: rieseguirli non rompe nulla.
- [ ] Output degli script sintetico (riepilogo finale), dettagli nei log su file.
- [ ] Contesto del server LLM impostato esplicitamente (es. `OLLAMA_CONTEXT_LENGTH`),
      mai lasciato al default.

## Non fare
- Non installare pacchetti di sistema senza indicarlo nel piano.
- Non stampare in chat log di installazione lunghi.
