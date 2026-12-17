"""Normalizzazione italiana per il TTS: ≥ 30 casi (FR-VOC-008, T-206)."""

from __future__ import annotations

import pytest

from jarvis.voice.normalize import normalize_it
from jarvis.voice.numbers_it import number_to_words


@pytest.mark.parametrize(
    ("n", "words"),
    [
        (0, "zero"),
        (1, "uno"),
        (8, "otto"),
        (21, "ventuno"),
        (23, "ventitré"),
        (28, "ventotto"),
        (56, "cinquantasei"),
        (100, "cento"),
        (103, "centotré"),
        (108, "centotto"),
        (180, "centottanta"),
        (999, "novecentonovantanove"),
        (1000, "mille"),
        (2026, "duemilaventisei"),
        (21000, "ventunomila"),
        (1_000_000, "un milione"),
        (2_500_000, "due milioni cinquecentomila"),
        (3_000_000_000, "tre miliardi"),
        (-5, "meno cinque"),
    ],
)
def test_number_to_words(n: int, words: str) -> None:
    assert number_to_words(n) == words


CASES = [
    # numeri
    ("Sette per otto fa 56, Signore.", "Sette per otto fa cinquantasei, Signore."),
    ("Ci sono 3.500 abitanti.", "Ci sono tremilacinquecento abitanti."),
    ("Pi greco vale circa 3,14.", "Pi greco vale circa tre virgola quattordici."),
    ("La temperatura è di -5 gradi.", "La temperatura è di meno cinque gradi."),
    ("7 x 8 = 56", "sette per otto uguale cinquantasei"),
    ("2 + 2 fa 4.", "due più due fa quattro."),
    ("Ha vinto 1.000.000 di euro.", "Ha vinto un milione di euro."),
    ("È uscito il 0,05 per mille.", "È uscito il zero virgola zero cinque per mille."),
    # orari
    ("La riunione è alle 16:30.", "La riunione è alle sedici e trenta."),
    ("Sveglia alle 7:05.", "Sveglia alle sette e cinque."),
    ("Partenza alle 9:00 in punto.", "Partenza alle nove in punto."),
    ("Il tramonto è verso le 16.45.", "Il tramonto è verso le sedici e quarantacinque."),
    # date
    ("Oggi è il 17/12/2026.", "Oggi è il diciassette dicembre duemilaventisei."),
    ("Scade il 1/3.", "Scade il primo marzo."),
    ("Nato il 5/6/90.", "Nato il cinque giugno duemilanovanta."),
    ("Il 1° maggio è festa.", "Il primo maggio è festa."),
    ("È arrivata 3ª.", "È arrivata terza."),
    # valute e percentuali
    ("Costa 3,20 €.", "Costa tre euro e venti."),
    ("Costa € 15.", "Costa quindici euro."),
    ("Paghi 1 € al giorno.", "Paghi un euro al giorno."),
    ("Sono 2,5 euro.", "Sono due euro e cinquanta."),
    ("Il libro costa $12.", "Il libro costa dodici dollari."),
    ("Luce al 50%.", "Luce al cinquanta per cento."),
    ("Interesse del 2,5%.", "Interesse del due virgola cinque per cento."),
    # unità
    ("Mancano 12 km.", "Mancano dodici chilometri."),
    ("Manca 1 km.", "Manca un chilometro."),
    ("Fuori ci sono 21 °C.", "Fuori ci sono ventuno gradi."),
    ("Limite di 130 km/h.", "Limite di centotrenta chilometri orari."),
    (
        "Aggiungi 200 g di farina e 1,5 l di latte.",
        "Aggiungi duecento grammi di farina e uno virgola cinque litri di latte.",
    ),
    ("Timer di 12 min.", "Timer di dodici minuti."),
    # sigle e simboli
    ("Collega la chiavetta USB al PC.", "Collega la chiavetta u esse bi al pi ci."),
    ("Accendi la TV e il WiFi.", "Accendi la ti vu e il uai fai."),
    ("Ricerca & sviluppo.", "Ricerca e sviluppo."),
    # formato non parlabile
    ("Ecco **la risposta** 🎉", "Ecco la risposta"),
    ("Vedi [Wikipedia](https://it.wikipedia.org) per dettagli.", "Vedi Wikipedia per dettagli."),
    ("Il sito è https://example.com, Signore.", "Il sito è, Signore."),
    ("- primo punto", "primo punto"),
    # testo senza nulla da fare
    ("Buongiorno, Signore. Come posso aiutarla?", "Buongiorno, Signore. Come posso aiutarla?"),
]


@pytest.mark.parametrize(("text", "spoken"), CASES)
def test_normalize_it(text: str, spoken: str) -> None:
    assert normalize_it(text) == spoken


def test_at_least_thirty_cases() -> None:
    assert len(CASES) >= 30
