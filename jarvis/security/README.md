# jarvis.security
> Scheda modulo: ≤ 50 righe. Le altre sessioni leggono QUESTA invece del codice.

**Scopo.** Permission Gate L0–L3, conferme, audit log e gestione dei contenuti non fidati.
**Stato.** in sviluppo — ultimo task: T-300

## API pubblica
```python
# claims.py — linea rossa "mai dichiarare un'azione senza ToolResult" (T-300)
is_action_claim(sentence) -> bool   # "ho impostato…", "l'ho inviata", "è stata salvata",
                                    # "la sveglia è impostata", "Fatto!"; no negazioni,
                                    # domande, ipotesi ("se è impostata"), passato con agente/data
```
Usato dall'Orchestrator tramite `core.honesty.ClaimFilter` (iniettato in `app.py`).

## Eventi
- Consuma: —
- Produce: —

## Dipendenze
- interne: `jarvis.core`
- esterne: —

## Limiti noti / TODO
- Regole a parole chiave: precisione prima del richiamo (52 casi in `tests/security`).
- Con strumenti (T-302) `allowed` = ToolResult positivo nel turno, non per singola azione.
