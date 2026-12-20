# jarvis.security
> Scheda modulo: ≤ 50 righe. Le altre sessioni leggono QUESTA invece del codice.

**Scopo.** Permission Gate L0–L3, conferme, audit log e gestione dei contenuti non fidati.
**Stato.** in sviluppo — ultimo task: T-305

## API pubblica
```python
# claims.py — linea rossa "mai dichiarare un'azione senza ToolResult" (T-300)
is_action_claim(sentence) -> bool   # "ho impostato…", "l'ho inviata", "è stata salvata",
                                    # "la sveglia è impostata", "Fatto!"; no negazioni,
                                    # domande, ipotesi ("se è impostata"), passato con agente/data
# gate.py — PolicyGate(cfg.security): PermissionGate di CONTRACTS §6 (regole nel codice)
await check(call, spec, ctx) -> Decision  # L0/L1 allow · L2 confirm · L3 deny, oppure confirm
                                          # se l3_enabled + pin · untrusted_in_turn: L1 → L2
verify_pin(text) -> bool                  # cifre della risposta == PIN (compare_digest)
pop_decision(call_id)                     # per l'audit
# audit.py — AuditLog(path).attach(bus, gate): SQLite append-only (trigger su UPDATE/DELETE)
records() -> list[dict]   # ts, turn_id, call_id, tool, args (segreti ***), level, verdict, ok, error
```
`app.py`: `claims` → `core.honesty.ClaimFilter`; Gate → ToolRouter; conferme → `core.confirm`.

Contenuti non fidati: `core/untrusted.py` (`wrap_untrusted`: delimitatori con codice casuale, niente
caratteri invisibili, max 6000 caratteri), applicato da `core.tool_loop` a ogni
`ToolResult(untrusted=True)`. 20 casi in `evals/m3/injection.yaml`, anche con modello che obbedisce.

## Eventi
- Consuma: `ToolCallCompleted` (audit, solo azioni L1+ passate dal Gate)
- Produce: —

## Dipendenze
- interne: `jarvis.core` · esterne: `sqlite3` (stdlib)

## Limiti noti / TODO
- Regole a parole chiave: precisione prima del richiamo (52 casi in `tests/security`).
- Con strumenti (T-302) `allowed` = ToolResult positivo nel turno, non per singola azione.
- Audit senza rotazione né export: retention e privacy in T-405.
