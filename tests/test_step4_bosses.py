from collections import Counter
from datetime import date, timedelta
from pathlib import Path

from app import create_app
from app.clock import FixedClock
from app.db import get_connection
from app.engine import replay_state


PROJECT_ROOT = Path(__file__).resolve().parent.parent
REAL_CSV_PATH = PROJECT_ROOT / "DSA Sheet - Leetcode.csv"
DAY_0 = date(2026, 1, 1)


def _day(n: int) -> date:
    return DAY_0 + timedelta(days=n)


def _log_medium_approach(client, clock, name="Mid Prob", idx=1, time_minutes=20):
    clock.set_date(DAY_0)
    resp = client.post(
        "/log",
        data={
            "name": name,
            "link": f"https://leetcode.com/problems/prob-{idx}/",
            "difficulty": "Medium",
            "main_topic": "Hashing",
            "other_topics": [],
            "time_minutes": str(time_minutes),
            "hint_category": "Approach",
            "notes": "",
            "date": DAY_0.isoformat(),
        },
    )
    assert resp.status_code == 302


def _pid(app, name="Mid Prob"):
    with app.app_context():
        return get_connection().execute(
            "SELECT id FROM problem WHERE name = ?", (name,)
        ).fetchone()["id"]


def _state(app):
    with app.app_context():
        return replay_state(get_connection(), app.extensions["clock"].today())


def test_due_on_day_7_not_day_6_and_button_refused_early(app, client, fixed_clock):
    _log_medium_approach(client, fixed_clock)
    pid = _pid(app)

    fixed_clock.set_date(_day(6))
    s6 = _state(app)
    assert len(s6["due_bosses"]) == 0
    assert len(s6["upcoming_bosses"]) == 1
    assert s6["upcoming_bosses"][0]["due_date"] == _day(7).isoformat()

    # Early rematch attempt is refused
    early = client.post(f"/rematches/{pid}", data={"outcome": "win", "hint_category": "None"})
    assert early.status_code == 400

    # Day 7: now due
    fixed_clock.set_date(_day(7))
    s7 = _state(app)
    assert len(s7["due_bosses"]) == 1
    assert s7["due_bosses"][0]["is_due"] is True


def test_win_day_7_with_nudge_adds_xp_upgrades_hint_next_due_day_21(app, client, fixed_clock):
    _log_medium_approach(client, fixed_clock)
    pid = _pid(app)

    # Initial XP for Medium + Approach = 22
    assert _state(app)["total_xp"] == 22

    fixed_clock.set_date(_day(7))
    resp = client.post(
        f"/rematches/{pid}",
        data={"hint_category": "Pattern nudge"},
        follow_redirects=True,
    )
    assert resp.status_code == 200

    state = _state(app)
    assert state["total_xp"] == 22 + 25
    prob = state["problems"][pid]
    assert prob["original_hint"] == "Approach"
    assert prob["effective_hint"] == "Pattern nudge"
    assert prob["initial_xp"] == 22

    assert len(state["due_bosses"]) == 0
    assert len(state["upcoming_bosses"]) == 1
    boss = state["upcoming_bosses"][0]
    assert boss["stage"] == 2
    assert boss["due_date"] == _day(21).isoformat()


def test_win_day_9_with_none_sets_next_due_day_23(app, client, fixed_clock):
    _log_medium_approach(client, fixed_clock)
    pid = _pid(app)

    fixed_clock.set_date(_day(9))
    resp = client.post(f"/rematches/{pid}", data={"hint_category": "None"})
    assert resp.status_code == 302

    state = _state(app)
    # Idle penalty kicked in on Day 8 (flooring Day 0's 22 XP to 0); Day 9 win earns +25 XP
    assert state["problems"][pid]["total_xp"] == 22 + 25
    assert state["total_xp"] == 25
    assert len(state["idle_events"]) == 1
    assert state["problems"][pid]["effective_hint"] == "None"
    assert state["upcoming_bosses"][0]["due_date"] == _day(23).isoformat()


def test_fail_with_approach_or_failed_button_returns_in_7_days(app, client, fixed_clock):
    _log_medium_approach(client, fixed_clock)
    pid = _pid(app)

    fixed_clock.set_date(_day(7))
    resp = client.post(f"/rematches/{pid}", data={"hint_category": "Approach"})
    assert resp.status_code == 302

    state = _state(app)
    assert state["total_xp"] == 22
    assert state["problems"][pid]["effective_hint"] == "Approach"
    assert state["upcoming_bosses"][0]["stage"] == 1
    assert state["upcoming_bosses"][0]["due_date"] == _day(14).isoformat()

    # Also test Failed button on Day 14
    fixed_clock.set_date(_day(14))
    resp2 = client.post(f"/rematches/{pid}", data={"action": "failed"})
    assert resp2.status_code == 302

    state2 = _state(app)
    assert state2["total_xp"] == 22
    assert state2["problems"][pid]["effective_hint"] == "Approach"
    assert state2["upcoming_bosses"][0]["due_date"] == _day(21).isoformat()


def test_overdue_penalty_day_11_once_still_same_on_day_15(app, client, fixed_clock):
    _log_medium_approach(client, fixed_clock)
    # Add an unrelated fast solve on Day 6 and Day 10 so idle penalty does not mask the -10 boss penalty
    client.post(
        "/log",
        data={
            "name": "Keep Active 1",
            "link": "https://leetcode.com/problems/keep-active-1/",
            "difficulty": "Easy",
            "main_topic": "Hashing",
            "other_topics": [],
            "time_minutes": "10",
            "hint_category": "None",
            "notes": "",
            "date": _day(6).isoformat(),
        },
    )
    client.post(
        "/log",
        data={
            "name": "Keep Active 2",
            "link": "https://leetcode.com/problems/keep-active-2/",
            "difficulty": "Easy",
            "main_topic": "Hashing",
            "other_topics": [],
            "time_minutes": "10",
            "hint_category": "None",
            "notes": "",
            "date": _day(10).isoformat(),
        },
    )

    # Day 10: still within 3-day grace window after Day 7 due date (22 + 30 + 30 = 82)
    fixed_clock.set_date(_day(10))
    assert _state(app)["total_xp"] == 82

    # Day 11: fourth day after due date begins -> -10 XP once
    fixed_clock.set_date(_day(11))
    s11 = _state(app)
    assert s11["total_xp"] == 82 - 10
    assert s11["due_bosses"][0]["overdue_penalty_applied"] is True
    assert sum(ev["xp"] for ev in s11["overdue_events"]) == -10

    # Day 15: still -10 only once (no daily repeat)
    fixed_clock.set_date(_day(15))
    s15 = _state(app)
    assert s15["total_xp"] == 82 - 10
    assert sum(ev["xp"] for ev in s15["overdue_events"]) == -10
    assert len(s15["due_bosses"]) == 1


def test_slow_boss_detection_easy_20_vs_21(app, client, fixed_clock):
    client.post(
        "/log",
        data={
            "name": "Fast Easy",
            "link": "https://leetcode.com/problems/fast-easy/",
            "difficulty": "Easy",
            "main_topic": "Hashing",
            "other_topics": [],
            "time_minutes": "20",
            "hint_category": "None",
            "notes": "",
            "date": DAY_0.isoformat(),
        },
    )
    client.post(
        "/log",
        data={
            "name": "Slow Easy",
            "link": "https://leetcode.com/problems/slow-easy/",
            "difficulty": "Easy",
            "main_topic": "Hashing",
            "other_topics": [],
            "time_minutes": "21",
            "hint_category": "None",
            "notes": "",
            "date": DAY_0.isoformat(),
        },
    )

    state = _state(app)
    boss_names = [b["name"] for b in state["bosses"]]
    assert "Fast Easy" not in boss_names
    assert "Slow Easy" in boss_names


def test_slow_no_hint_boss_won_with_nudge_keeps_none_hint(app, client, fixed_clock):
    client.post(
        "/log",
        data={
            "name": "Slow No Hint",
            "link": "https://leetcode.com/problems/slow-no-hint/",
            "difficulty": "Easy",
            "main_topic": "Hashing",
            "other_topics": [],
            "time_minutes": "25",
            "hint_category": "None",
            "notes": "",
            "date": DAY_0.isoformat(),
        },
    )
    pid = _pid(app, "Slow No Hint")

    fixed_clock.set_date(_day(7))
    client.post(f"/rematches/{pid}", data={"hint_category": "Pattern nudge"})

    state = _state(app)
    assert state["problems"][pid]["effective_hint"] == "None"
    assert state["total_xp"] == 30 + 10


def test_win_both_rematches_removes_boss_problem_count_unchanged(app, client, fixed_clock):
    _log_medium_approach(client, fixed_clock)
    pid = _pid(app)

    fixed_clock.set_date(_day(7))
    client.post(f"/rematches/{pid}", data={"hint_category": "Pattern nudge"})
    fixed_clock.set_date(_day(21))
    client.post(f"/rematches/{pid}", data={"hint_category": "None"})

    state = _state(app)
    assert len(state["bosses"]) == 0
    assert len(state["due_bosses"]) == 0
    assert len(state["upcoming_bosses"]) == 0
    assert state["problems"][pid]["total_xp"] == 22 + 25 + 25
    assert state["problem_count"] == 1
    assert state["problems"][pid]["effective_hint"] == "None"


def test_import_real_csv_schedules_38_bosses_3_per_day_from_day_7_to_day_19(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    csv_text = REAL_CSV_PATH.read_text(encoding="utf-8")
    resp = client.post("/import", data={"action": "confirm", "csv_text": csv_text})
    assert resp.status_code == 302

    state = _state(app)
    bosses = state["bosses"]
    assert len(bosses) == 38

    by_due = Counter(b["due_date"] for b in bosses)
    for d in range(7, 19):
        assert by_due[_day(d).isoformat()] == 3, f"Expected 3 bosses on Day {d}"
    assert by_due[_day(19).isoformat()] == 2
    assert len(by_due) == 13


def test_bosses_page_disables_future_rematch_buttons(app, client, fixed_clock):
    _log_medium_approach(client, fixed_clock)
    fixed_clock.set_date(_day(6))
    resp = client.get("/bosses")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "Mid Prob" in html
    assert "disabled" in html
