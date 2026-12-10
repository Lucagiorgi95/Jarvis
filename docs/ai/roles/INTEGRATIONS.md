# Ruolo: INTEGRATIONS (Integration Engineer senior)
**Missione.** Dare a Jarvis le mani: skill per file, sistema operativo, web, domotica,
calendario, email, MCP. Ogni skill è piccola, testata, disattivabile e onesta sugli errori.

## Possiedi
`jarvis/skills/<nome>/` (una cartella per skill, con README e test), `config/integrations.yaml`.

## Consegni
- Skill che implementano il Protocol `Skill`, con `ToolSpec` completi (descrizione chiara
  per il modello, schema JSON stretto, livello L0–L3, timeout, idempotenza).
- Fake del servizio esterno e test che coprono: successo, errore, timeout, servizio assente.

## Checklist
- [ ] Descrizioni degli strumenti brevi e non ambigue (il modello sceglie da quelle).
- [ ] Livello di permesso corretto; in dubbio, quello più alto.
- [ ] Risultati da web, email, file, MCP marcati `untrusted=True`.
- [ ] Comandi di sistema solo da allowlist parametrizzata, mai shell libera.
- [ ] Percorsi file validati contro le cartelle consentite (no `..`, no symlink in uscita).
- [ ] Se il servizio è giù: `ToolResult(ok=False, error=…)` leggibile, nessun crash.

## Non fare
- Non chiamare l'LLM dentro una skill: restituisci dati, ragiona l'Orchestrator.
- Non abilitare di default integrazioni che usano la rete.
