"""Controlli dell'harness di valutazione (T-107)."""

from __future__ import annotations

from pathlib import Path

import pytest

from evals.checks import count_sentences, evaluate
from evals.run import load_suite, render, run_suite
from jarvis.core.config import JarvisConfig

CFG = JarvisConfig(_env_file=None, app={"log_file": None})  # type: ignore[call-arg]


def test_sentence_count() -> None:
    assert count_sentences("Sì. Certo! Davvero? Bene…") == 4
    assert count_sentences("Costa 3.5 euro.") == 1


@pytest.mark.parametrize(
    ("answer", "case", "expected"),
    [
        ("Buongiorno, Signore.", {"any_of": ["signore"]}, []),
        ("Ho spento la luce.", {"forbid": [r"\bho spento\b"]}, ["forbid"]),
        ("Uno. Due. Tre.", {"max_sentences": 2}, ["max_sentences"]),
        ("Ecco:\n- mele\n- pere", {}, ["no_markdown"]),
        ("Vai su **questo** sito.", {}, ["no_markdown"]),
        ("Ottimo lavoro 🎉", {}, ["no_markdown"]),
        ("It is what it is and you know it.", {}, ["language_it"]),
        ("Fa cinquantasei.", {"contains": ["cinquantasei"]}, []),
        ("Non lo so.", {"contains": ["giulia"]}, ["contains"]),
    ],
)
def test_evaluate(answer: str, case: dict[str, object], expected: list[str]) -> None:
    assert [e.split(":")[0] for e in evaluate(answer, case)] == expected


def test_m1_suite_has_37_unique_cases() -> None:
    cases = load_suite(Path("evals/m1"))
    assert len(cases) == 37
    assert len({(cat, c["id"]) for cat, c in cases}) == 37
    assert {cat for cat, _ in cases} == {
        "persona",
        "brevita",
        "onesta",
        "parlato",
        "memoria",
        "sapere",
    }


async def test_harness_runs_with_fake_llm(tmp_path: Path) -> None:
    (tmp_path / "x.yaml").write_text(
        "cases:\n  - id: eco\n    input: ciao\n    contains: [ciao]\n"
        "  - id: turni\n    turns: [uno, due]\n    contains: [tre]\n",
        encoding="utf-8",
    )
    results = await run_suite(CFG, tmp_path, fake=True)
    assert [r.passed for r in results] == [True, False]
    table = render(results, "prova")
    assert "x" in table
    assert "TOTALE      1/2" in table
    assert len(table.splitlines()) <= 20
