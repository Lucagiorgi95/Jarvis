"""`jarvis doctor`: aggregazione dei controlli ed exit code (T-007)."""

from __future__ import annotations

import asyncio

from jarvis.app_doctor import CheckResult, exit_code, render, run_checks
from jarvis.core.config import JarvisConfig

CFG = JarvisConfig(_env_file=None)  # type: ignore[call-arg]


async def ok(cfg: JarvisConfig) -> CheckResult:
    return CheckResult("Ok", "ok", "tutto bene")


async def warn(cfg: JarvisConfig) -> CheckResult:
    return CheckResult("Avviso", "warn", "attenzione", "fai qualcosa")


async def fail(cfg: JarvisConfig) -> CheckResult:
    return CheckResult("Errore", "fail", "rotto", "ripara")


async def broken(cfg: JarvisConfig) -> CheckResult:
    raise RuntimeError("bug nel controllo")


async def slow(cfg: JarvisConfig) -> CheckResult:
    await asyncio.sleep(5)
    return CheckResult("Lento", "ok", "")


async def test_all_ok_exit_zero() -> None:
    results = await run_checks(CFG, [ok, ok])
    assert exit_code(results) == 0


async def test_warning_does_not_fail() -> None:
    results = await run_checks(CFG, [ok, warn])
    assert exit_code(results) == 0
    assert "→ fai qualcosa" in render(results)


async def test_failure_sets_exit_code_and_shows_fix() -> None:
    results = await run_checks(CFG, [ok, fail])
    assert exit_code(results) == 1
    text = render(results)
    assert "❌" in text
    assert "→ ripara" in text


async def test_broken_and_slow_checks_are_contained() -> None:
    results = await run_checks(CFG, [broken, slow, ok], timeout_s=0.1)
    assert [r.status for r in results] == ["fail", "fail", "ok"]
    assert "bug nel controllo" in results[0].detail
    assert "nessuna risposta" in results[1].detail
