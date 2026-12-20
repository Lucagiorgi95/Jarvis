"""Skill reminder e system_info (T-304b, FR-TOOL-005/008)."""

from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any
from uuid import uuid4

import pytest

from jarvis.core.bus import EventBus
from jarvis.core.config import load
from jarvis.core.contracts import ToolContext
from jarvis.core.events import Event, SpeakRequest
from jarvis.skills.builtin.reminder import ReminderSkill, due_time
from jarvis.skills.builtin.system_info import SystemInfoSkill, describe, read_system
from jarvis.skills.registry import SkillDeps, load_registry
from jarvis.skills.router import ToolRouter

CTX = ToolContext(turn_id=uuid4())
NOW = datetime(2026, 12, 17, 17, 29)


@pytest.mark.parametrize(
    ("at", "minutes", "expected"),
    [
        ("18:00", None, datetime(2026, 12, 17, 18, 0)),
        ("7", None, datetime(2026, 12, 18, 7, 0)),
        ("17.29", None, datetime(2026, 12, 18, 17, 29)),
        (None, 30, datetime(2026, 12, 17, 17, 59)),
    ],
)
def test_due_time(at: str | None, minutes: float | None, expected: datetime) -> None:
    assert due_time(NOW, at, minutes) == expected


@pytest.mark.parametrize(
    ("at", "minutes"), [("25:00", None), ("domani", None), (None, 0), (None, None)]
)
def test_due_time_rejects(at: str | None, minutes: float | None) -> None:
    with pytest.raises(ValueError):
        due_time(NOW, at, minutes)


async def rig() -> tuple[ReminderSkill, list[Event], EventBus]:
    bus, seen = EventBus(), []

    async def keep(ev: Event) -> None:
        seen.append(ev)

    bus.subscribe(SpeakRequest, keep)
    return ReminderSkill(SkillDeps(bus=bus, now=lambda: NOW), "Signore"), seen, bus


async def test_reminder_rings_with_text() -> None:
    skill, seen, bus = await rig()
    added = await skill.execute("add_reminder", {"text": "chiamare Marco", "in_minutes": 0.01}, CTX)
    assert added.ok and added.content == "promemoria «chiamare Marco» impostato per oggi alle 17:29"
    await asyncio.sleep(0.8)
    await bus.close()
    assert [e.text for e in seen] == ["Signore, le ricordo: chiamare Marco."]  # type: ignore[attr-defined]


async def test_alarm_without_text_list_and_cancel() -> None:
    skill, seen, bus = await rig()
    added = await skill.execute("add_reminder", {"at": "07:00"}, CTX)
    assert added.content == "sveglia impostata per domani alle 07:00"
    await skill.execute("add_reminder", {"text": "pane", "at": "18:30"}, CTX)
    assert (await skill.execute("list_reminders", {}, CTX)).content == "18:30 pane; 07:00 sveglia"
    assert (await skill.execute("cancel_reminder", {"text": "pane"}, CTX)).ok
    assert not (await skill.execute("cancel_reminder", {"text": "latte"}, CTX)).ok
    await skill.aclose()
    assert (await skill.execute("list_reminders", {}, CTX)).content.startswith("nessun")
    await bus.close()
    assert seen == []


FAKE: dict[str, Any] = {
    "cpu_percent": 12.0, "ram_used_gb": 7.34, "ram_total_gb": 32.0, "disk_free_gb": 210.4,
    "disk_total_gb": 931.5, "battery_percent": None, "plugged": None,
}  # fmt: skip


async def test_system_info_desktop() -> None:
    result = await SystemInfoSkill(probe=lambda: FAKE).execute("get_system_info", {}, CTX)
    assert result.content == (
        "CPU al 12%; RAM 7,3 GB usati su 32; disco 210 GB liberi su 932; "
        "nessuna batteria (computer fisso)"
    )


def test_system_info_laptop_and_real_probe() -> None:
    laptop = {**FAKE, "battery_percent": 54.0, "plugged": False}
    assert describe(laptop).endswith("batteria al 54%, a batteria")
    real = read_system()  # psutil reale: solo forma, nessun valore atteso
    assert 0 <= real["cpu_percent"] <= 100 and real["ram_total_gb"] > 0


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Ricordami di chiamare Marco alle 18", "add_reminder"),
        ("Svegliami alle 7", "add_reminder"),
        ("Che promemoria ho?", "list_reminders"),
        ("Quanta batteria ho?", "get_system_info"),
        ("Quanta memoria RAM sto usando?", "get_system_info"),
    ],
)
def test_router_picks_new_skills(text: str, expected: str) -> None:
    router = ToolRouter(load_registry(load()))
    assert expected in {t.name for t in router.tools_for(text)}


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Quanto dista la Luna dalla Terra?", False),  # niente passo di decisione inutile
        ("Quanti giorni ha febbraio?", False),
        ("Quanto fa sette per otto?", True),
        ("Quanta batteria ho?", True),
    ],
)
def test_how_much_alone_does_not_call_tools(text: str, expected: bool) -> None:
    router = ToolRouter(load_registry(load()))
    assert bool(router.tools_for(text)) is expected
