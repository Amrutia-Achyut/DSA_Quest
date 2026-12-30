from datetime import date, timedelta

from app.db import get_connection
from app.engine import replay_state


DAY_0 = date(2026, 1, 1)


def _day(n: int) -> date:
    return DAY_0 + timedelta(days=n)


def _log(client, idx, *, day_num=0, difficulty="Medium", hint="None", time_minutes=20, topic="Hashing"):
    d = _day(day_num).isoformat()
    resp = client.post(
        "/log",
        data={
            "name": f"Prob {idx}",
            "link": f"https://leetcode.com/problems/prob-{idx}/",
            "difficulty": difficulty,
            "main_topic": topic,
            "other_topics": [],
            "time_minutes": str(time_minutes),
            "hint_category": hint,
            "notes": "",
            "date": d,
        },
    )
    assert resp.status_code == 302


def _meet_goal_on_day(client, day_num, prefix="g"):
    _log(client, f"{prefix}-{day_num}-a", day_num=day_num, difficulty="Medium", hint="None", time_minutes=20)
    _log(client, f"{prefix}-{day_num}-b", day_num=day_num, difficulty="Medium", hint="None", time_minutes=20)


def _state(app):
    with app.app_context():
        return replay_state(get_connection(), app.extensions["clock"].today())


def test_two_unhinted_mediums_meet_daily_goal(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    _meet_goal_on_day(client, 0)
    state = _state(app)
    assert state["today_xp"] == 140
    assert state["daily_goal_met"] is True
    assert state["streak"] == 1
    assert state["freezes"] == 1


def test_one_none_and_one_nudge_medium_does_not_meet_goal(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    _log(client, "a", day_num=0, difficulty="Medium", hint="None", time_minutes=20)
    _log(client, "b", day_num=0, difficulty="Medium", hint="Pattern nudge", time_minutes=20)
    state = _state(app)
    assert state["today_xp"] == 115
    assert state["daily_goal_met"] is False
    assert state["streak"] == 0


def test_streak_7_days_earns_2_freezes(app, client, fixed_clock):
    for d in range(7):
        _meet_goal_on_day(client, d)
    fixed_clock.set_date(_day(6))
    state = _state(app)
    assert state["streak"] == 7
    assert state["freezes"] == 2


def test_streak_14_and_30_days_caps_freezes_at_3(app, client, fixed_clock):
    for d in range(14):
        _meet_goal_on_day(client, d)
    fixed_clock.set_date(_day(13))
    s14 = _state(app)
    assert s14["streak"] == 14
    assert s14["freezes"] == 3

    for d in range(14, 30):
        _meet_goal_on_day(client, d)
    fixed_clock.set_date(_day(29))
    s30 = _state(app)
    assert s30["streak"] == 30
    assert s30["freezes"] == 3

    # Day 60 also stays capped at 3
    for d in range(30, 60):
        _meet_goal_on_day(client, d)
    fixed_clock.set_date(_day(59))
    s60 = _state(app)
    assert s60["streak"] == 60
    assert s60["freezes"] == 3


def test_miss_one_day_uses_freeze_miss_another_resets_then_restart(app, client, fixed_clock):
    for d in range(3):
        _meet_goal_on_day(client, d)

    # On Day 4: Day 3 was missed (freeze consumed), Day 4 is still in progress
    fixed_clock.set_date(_day(4))
    s4 = _state(app)
    assert s4["streak"] == 3
    assert s4["freezes"] == 0

    # On Day 5: Day 4 was also missed with 0 freezes -> streak resets to 0
    fixed_clock.set_date(_day(5))
    s5 = _state(app)
    assert s5["streak"] == 0
    assert s5["freezes"] == 0

    # Meet goal again on Day 5 -> new streak 1, 1 freeze
    _meet_goal_on_day(client, 5)
    s5_after = _state(app)
    assert s5_after["streak"] == 1
    assert s5_after["freezes"] == 1


def test_idle_through_day_7_no_xp_lost(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    _log(client, 1, day_num=0, difficulty="Medium", hint="None", time_minutes=20)
    xp_day_0 = _state(app)["total_xp"]

    fixed_clock.set_date(_day(7))
    assert _state(app)["total_xp"] == xp_day_0


def test_idle_through_day_10_from_500_xp_gives_320_xp(app, client, fixed_clock):
    # 500 XP with zero bosses: 3 Hard no-hint <=45m (3*150=450) -> wait: 150*3=450 + 30=480,
    # or 5 Medium no-hint (350) + 1 Hard no-hint 45m (150) = 500 XP, all fast no-hint => 0 bosses!
    for i in range(5):
        _log(client, f"m{i}", day_num=0, difficulty="Medium", hint="None", time_minutes=20)
    _log(client, "h0", day_num=0, difficulty="Hard", hint="None", time_minutes=40)

    fixed_clock.set_date(DAY_0)
    s0 = _state(app)
    assert s0["total_xp"] == 500
    assert len(s0["bosses"]) == 0

    fixed_clock.set_date(_day(10))
    s10 = _state(app)
    assert s10["total_xp"] == 320


def test_xp_penalty_never_drops_below_zero(app, client, fixed_clock):
    _log(client, 1, day_num=0, difficulty="Easy", hint="None", time_minutes=10)  # 30 XP
    fixed_clock.set_date(_day(20))
    assert _state(app)["total_xp"] == 0


def test_import_starts_idle_clock_but_not_streak(app, client, fixed_clock):
    # Import 200 XP worth of problems on Day 0
    rows = [
        "Sr. No.,Name,Difficulty,Revision Rate,Link,Notes,Topic",
        "1,Imp 1,Medium,Just See Notes,https://leetcode.com/problems/imp-1/,n,Array",
        "2,Imp 2,Medium,Just See Notes,https://leetcode.com/problems/imp-2/,n,Array",
        "3,Imp 3,Medium,Just See Notes,https://leetcode.com/problems/imp-3/,n,Array",
    ]
    csv_text = "\n".join(rows)
    fixed_clock.set_date(DAY_0)
    client.post("/import", data={"action": "confirm", "csv_text": csv_text})

    s0 = _state(app)
    assert s0["total_xp"] == 210
    assert s0["today_xp"] == 0
    assert s0["daily_goal_met"] is False
    assert s0["streak"] == 0

    # Idle clock started on Day 0 -> Day 8 loses 60 XP
    fixed_clock.set_date(_day(8))
    s8 = _state(app)
    assert s8["total_xp"] == 210 - 60
