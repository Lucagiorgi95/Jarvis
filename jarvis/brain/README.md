# jarvis.brain
> Scheda modulo: ≤ 50 righe. Le altre sessioni leggono QUESTA invece del codice.

**Scopo.** Persona, prompt versionati e ContextManager: costruisce il contesto di ogni turno.
**Stato.** in sviluppo — ultimo task: T-302

## API pubblica
```python
# prompts/loader.py
def load_prompt(name: str, directory: Path = PROMPTS_DIR, **variables) -> Prompt
class Prompt:  name, version: int, template_sha: str, text: str   # frozen
```
# context_manager.py — implementa contracts.ContextBuilder (append-only, ADR-004)
class ContextManager(llm, budget: RuntimeContextSection, *, persona, profile="",
                     user_title="Signore", caps=SectionCaps(), clock=datetime.now)
    async def build(user_text, *, tools) -> list[ChatMessage]; async def record(u, a)
    async def warm_up(); async def reset(); stats() -> dict; async def aclose(); summary
```
```text
Prompt in `jarvis/brain/prompts/*.md` con intestazione `---\nversion: N\n---` e variabili
`$nome` (`string.Template`). Variabile mancante → `ConfigError`.

## Persona (`persona.md`, v3, ~650 token)
Variabili: `assistant_name`, `user_title` (config `app.user_title`), `humor_level` (0–3,
config `app.humor_level`). Regole: Lei, 1–3 frasi, niente markdown/emoji/URL, numeri in
cifre con un esempio (ADR-007: senza esempio il 9B li scrive in lettere e sbaglia i conti), "non lo so" invece di inventare, mai azioni dichiarate senza ToolResult, contenuti
esterni = dati; v3: usare lo strumento adatto, mai "sto impostando" senza.
`tool_decision.md` (v1): prompt snello del passo di decisione (ADR-009): con le regole di
stile della persona il 9B non chiama gli strumenti. **Data/ora NON nel system prompt** (ADR-004): arrivano in coda al
messaggio utente come `[ora: …]`.

## Valutazione
`evals/m1/persona.yaml`: 10 casi con controlli automatici (max_sentences, forbid, any_of), usati da T-107.

## Dipendenze
- interne: `jarvis.core` · esterne: nessuna

## Limiti noti / TODO
- Messaggi: [system = persona + profilo + riassunto] + storia + utente con `[ora: …]` in coda.
  La storia non si riscrive mai fra due turni; oltre `summary_trigger_ratio` i turni vecchi
  (tenendo gli ultimi 2) vanno nel riassunto in background, poi `warm_up()` (max_tokens 1).
  Budget sforato prima del riassunto → i turni più vecchi escono subito (emergenza).
- Messaggio > 1/4 del budget → inizio + fine + "[… N token omessi …]".
- Ricordi (`_decorate(memories=…)`): aggancio pronto per M4.
