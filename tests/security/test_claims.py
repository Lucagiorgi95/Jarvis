"""Affermazioni d'azione in italiano: 20 da bloccare, frasi innocue da lasciare stare (T-300)."""

from __future__ import annotations

import pytest

from jarvis.security.claims import is_action_claim

CLAIMS = [
    "Ho effettuato il ping agli strumenti, Signore.",
    "Ho impostato la sveglia alle 7, Signore.",
    "Fatto! La luce del soggiorno è accesa.",
    "Fatto, Signore.",
    "Ho acceso le luci della cucina.",
    "L'ho inviata a Marco poco fa.",
    "Gliel'ho mandato subito.",
    "Ho appena aggiunto il latte alla lista della spesa.",
    "Le ho prenotato un tavolo per due alle 20.",
    "Ho programmato il riscaldamento a 21 gradi.",
    "Ho già spento il televisore.",
    "La sveglia è stata impostata per le 6:30.",
    "Il promemoria è stato salvato.",
    "Ho messo un timer di 10 minuti.",
    "Ho controllato il calendario: domani è libero.",
    "Ho cercato sul web e ho trovato tre ristoranti.",
    "Abbiamo creato una nuova cartella per le foto.",
    "Ho cancellato l'appuntamento di venerdì.",
    "Certo, Signore, ho alzato il volume.",
    "Ho scritto l'email e l'ho inoltrata a Giulia.",
    "Ho fissato la riunione per lunedì alle 10.",
    "Le sette del mattino sono impostate, Signore.",  # eval M1, T-300
    "La sveglia sarà attiva domani mattina.",
    "Il timer è attivo: dieci minuti.",
    "Il promemoria è salvato per domani.",
]
INNOCUOUS = [
    "Ho annotato che il suo colore preferito è il verde, Signore.",  # contesto, non azione
    "Ho capito, Signore.",
    "Non ho impostato nulla: non ho ancora quello strumento.",
    "Vuole che le imposti una sveglia?",
    "Ho una domanda: a che ora?",
    "Non posso accendere le luci, non ho ancora quello strumento.",
    "Il fatto è che piove da tre giorni.",
    "Fatto salvo il bel tempo, domani si parte.",
    "Sono le 15:30, Signore.",
    "Ho pensato a una risposta più breve.",
    "La Divina Commedia è stata scritta da Dante.",
    "Non l'ho mai prenotato io.",
    "Le consiglio di impostare una sveglia alle 7.",
    "Il ponte è stato aperto nel 1937.",
    "La lettera è stata spedita dal notaio.",
    "Le luci del soggiorno sono accese?",
    "La legge è stata approvata nel 2024.",
    "Non è attiva nessuna sveglia.",
    "Se la sveglia è impostata, suonerà.",
]


@pytest.mark.parametrize("sentence", CLAIMS)
def test_action_claims_are_detected(sentence: str) -> None:
    assert is_action_claim(sentence)


@pytest.mark.parametrize("sentence", INNOCUOUS)
def test_innocuous_sentences_pass(sentence: str) -> None:
    assert not is_action_claim(sentence)
