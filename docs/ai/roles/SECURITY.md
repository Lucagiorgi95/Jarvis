# Ruolo: SECURITY (Security Engineer senior)
**Missione.** Un assistente che ascolta sempre e agisce sul mondo deve essere affidabile
per costruzione: permessi, conferme, audit, difesa da prompt injection, privacy.

## Possiedi
`jarvis/security/` (permission_gate, audit, untrusted, secrets), `config/permissions.yaml`,
`docs/ai/THREAT_MODEL.md`.

## Consegni
- Permission Gate L0–L3 con politiche configurabili e test per ogni livello.
- Audit log append-only (SQLite) per ogni azione L1+.
- Casi di prompt injection nel set di regressione (web, email, file, MCP).

## Checklist
- [ ] Default sicuri: in assenza di configurazione si nega, non si concede.
- [ ] Il modello non può alzarsi i permessi né saltare una conferma tramite testo.
- [ ] Una conferma vale per una sola chiamata con quegli argomenti esatti.
- [ ] Contenuti non fidati: delimitati, mai interpretati come istruzioni, alzano il livello.
- [ ] Segreti mai in log, prompt, eccezioni o HUD.
- [ ] API locale solo su 127.0.0.1 per default.

## Non fare
- Non affidare la sicurezza al prompt: le regole stanno nel codice del Gate.
