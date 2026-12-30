from datetime import date, timedelta
import csv
import io
import json
from pathlib import Path

from app.db import get_connection
from app.engine import evaluate_rank, is_boss_solve, replay_state


PROJECT_ROOT = Path(__file__).resolve().parent.parent
REAL_CSV_PATH = PROJECT_ROOT / "DSA Sheet - Leetcode.csv"
DAY_0 = date(2026, 1, 1)


def _day(n: int) -> date:
    return DAY_0 + timedelta(days=n)


def _log(
    client,
    idx,
    *,
    day_num=0,
    difficulty="Medium",
    hint="None",
    time_minutes=20,
    topic="Hashing",
    other_topics=None,
    notes="",
    name=None,
):
    resp = client.post(
        "/log",
        data={
            "name": name or f"Prob {idx}",
            "link": f"https://leetcode.com/problems/prob-{idx}/",
            "difficulty": difficulty,
            "main_topic": topic,
            "other_topics": other_topics or [],
            "time_minutes": "" if time_minutes is None else str(time_minutes),
            "hint_category": hint,
            "notes": notes,
            "date": _day(day_num).isoformat(),
        },
    )
    return resp


def _pid(app, name):
    with app.app_context():
        return get_connection().execute(
            "SELECT id FROM problem WHERE name = ?", (name,)
        ).fetchone()["id"]


def _state(app):
    with app.app_context():
        return replay_state(get_connection(), app.extensions["clock"].today())


# ---------------------------------------------------------------------------
# Boss detection, thresholds, penalties, and rematch edge cases
# ---------------------------------------------------------------------------

def test_slow_thresholds_medium_and_hard_and_blank_time():
    assert is_boss_solve("Medium", "None", 35) is False
    assert is_boss_solve("Medium", "None", 36) is True
    assert is_boss_solve("Hard", "None", 60) is False
    assert is_boss_solve("Hard", "None", 61) is True
    # Blank time with no hint is never slow/boss
    assert is_boss_solve("Easy", "None", None) is False
    assert is_boss_solve("Medium", "None", None) is False
    assert is_boss_solve("Hard", "None", None) is False
    # Any hint triggers boss regardless of time
    assert is_boss_solve("Easy", "Pattern nudge", 1) is True
    assert is_boss_solve("Hard", "Full solution", None, attempt_type="import") is True


def test_rematch_win_xp_and_overdue_penalties_easy_and_hard(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    # Keep active with small solves so idle penalty doesn't mask exact boss math
    _log(client, "e-win", day_num=0, difficulty="Easy", hint="Approach", time_minutes=10)       # 10 XP
    _log(client, "h-win", day_num=0, difficulty="Hard", hint="Approach", time_minutes=30)       # 40 XP
    _log(client, "e-ov", day_num=0, difficulty="Easy", hint="Approach", time_minutes=10)        # 10 XP
    _log(client, "h-ov", day_num=0, difficulty="Hard", hint="Approach", time_minutes=30)        # 40 XP
    # Active buffer on Day 6 and Day 10
    _log(client, "buf-6", day_num=6, difficulty="Easy", hint="None", time_minutes=10)           # 30 XP
    _log(client, "buf-10", day_num=10, difficulty="Easy", hint="None", time_minutes=10)         # 30 XP
    # Total Day 0..10 before penalties: 10+40+10+40+30+30 = 160 XP

    fixed_clock.set_date(_day(7))
    assert client.post(f"/rematches/{_pid(app, 'Prob e-win')}", data={"hint_category": "None"}).status_code == 302
    assert client.post(f"/rematches/{_pid(app, 'Prob h-win')}", data={"hint_category": "Pattern nudge"}).status_code == 302
    # +10 (Easy win) + 45 (Hard win) = +55 => 215 XP

    # Day 10 (last day of 3-day grace window): no overdue penalty yet
    fixed_clock.set_date(_day(10))
    s10 = _state(app)
    assert len(s10["overdue_events"]) == 0
    assert s10["total_xp"] == 215

    # Day 11: Easy overdue -5, Hard overdue -20 => -25 => 190 XP
    fixed_clock.set_date(_day(11))
    s11 = _state(app)
    assert sum(e["xp"] for e in s11["overdue_events"]) == -25
    assert s11["total_xp"] == 190


def test_late_rematch_attempt_on_day_11_still_incurs_overdue_penalty(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    _log(client, "late", day_num=0, difficulty="Medium", hint="Approach", time_minutes=20)      # 22 XP
    _log(client, "buf-6", day_num=6, difficulty="Easy", hint="None", time_minutes=10)           # 30 XP
    _log(client, "buf-10", day_num=10, difficulty="Easy", hint="None", time_minutes=10)         # 30 XP

    # Attempt on Day 11 (past Day 10 grace deadline) -> penalized -10 before win +25
    fixed_clock.set_date(_day(11))
    resp = client.post(f"/rematches/{_pid(app, 'Prob late')}", data={"hint_category": "None"})
    assert resp.status_code == 302

    state = _state(app)
    assert sum(e["xp"] for e in state["overdue_events"]) == -10
    assert state["total_xp"] == 22 + 30 + 30 - 10 + 25


def test_stage_2_win_with_nudge_does_not_downgrade_stage_1_none_hint(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    _log(client, "m", day_num=0, difficulty="Medium", hint="Approach", time_minutes=20)
    pid = _pid(app, "Prob m")

    fixed_clock.set_date(_day(7))
    client.post(f"/rematches/{pid}", data={"hint_category": "None"})
    assert _state(app)["problems"][pid]["effective_hint"] == "None"

    fixed_clock.set_date(_day(21))
    client.post(f"/rematches/{pid}", data={"hint_category": "Pattern nudge"})
    state = _state(app)
    assert state["problems"][pid]["effective_hint"] == "None"
    assert len(state["bosses"]) == 0


def test_rematch_full_solution_fails_and_resets_idle_clock(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    _log(client, "m", day_num=0, difficulty="Medium", hint="Approach", time_minutes=20)
    _log(client, "big", day_num=0, difficulty="Hard", hint="None", time_minutes=40)  # 150 XP buffer
    pid = _pid(app, "Prob m")

    # Fail rematch with Full solution on Day 7 -> resets idle clock, returns Day 14, 0 XP
    fixed_clock.set_date(_day(7))
    resp = client.post(f"/rematches/{pid}", data={"hint_category": "Full solution"})
    assert resp.status_code == 302

    # On Day 14 (7 days after failed rematch): still NO idle penalty because rematch attempt counted!
    fixed_clock.set_date(_day(14))
    s14 = _state(app)
    assert len(s14["idle_events"]) == 0
    assert s14["problems"][pid]["effective_hint"] == "Approach"
    assert s14["due_bosses"][0]["due_date"] == _day(14).isoformat()


def test_edit_slow_solve_to_fast_removes_boss_and_none_to_approach_adds_boss(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    _log(client, "toggle", day_num=0, difficulty="Easy", hint="None", time_minutes=25)
    pid = _pid(app, "Prob toggle")
    assert len(_state(app)["bosses"]) == 1

    # Edit time 25 -> 20: no longer a boss
    client.post(
        f"/problems/{pid}/edit",
        data={
            "name": "Prob toggle",
            "link": "https://leetcode.com/problems/prob-toggle/",
            "difficulty": "Easy",
            "main_topic": "Hashing",
            "other_topics": [],
            "time_minutes": "20",
            "hint_category": "None",
            "notes": "",
            "date": DAY_0.isoformat(),
        },
    )
    assert len(_state(app)["bosses"]) == 0

    # Edit hint None -> Approach: becomes a boss again
    client.post(
        f"/problems/{pid}/edit",
        data={
            "name": "Prob toggle",
            "link": "https://leetcode.com/problems/prob-toggle/",
            "difficulty": "Easy",
            "main_topic": "Hashing",
            "other_topics": [],
            "time_minutes": "20",
            "hint_category": "Approach",
            "notes": "",
            "date": DAY_0.isoformat(),
        },
    )
    assert len(_state(app)["bosses"]) == 1


def test_delete_problem_cascades_attempts_and_rematch(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    _log(client, "del", day_num=0, difficulty="Medium", hint="Approach", time_minutes=20)
    pid = _pid(app, "Prob del")
    fixed_clock.set_date(_day(7))
    client.post(f"/rematches/{pid}", data={"hint_category": "Pattern nudge"})

    with app.app_context():
        conn = get_connection()
        assert conn.execute("SELECT COUNT(*) AS c FROM attempt WHERE problem_id = ?", (pid,)).fetchone()["c"] == 2
        assert conn.execute("SELECT COUNT(*) AS c FROM rematch WHERE problem_id = ?", (pid,)).fetchone()["c"] == 1

    client.post(f"/problems/{pid}/delete")

    with app.app_context():
        conn = get_connection()
        assert conn.execute("SELECT COUNT(*) AS c FROM problem WHERE id = ?", (pid,)).fetchone()["c"] == 0
        assert conn.execute("SELECT COUNT(*) AS c FROM attempt WHERE problem_id = ?", (pid,)).fetchone()["c"] == 0
        assert conn.execute("SELECT COUNT(*) AS c FROM rematch WHERE problem_id = ?", (pid,)).fetchone()["c"] == 0

    assert _state(app)["total_xp"] == 0


def test_rematch_error_handling_404_and_invalid_outcome(app, client, fixed_clock):
    assert client.post("/rematches/99999", data={"hint_category": "None"}).status_code == 404

    fixed_clock.set_date(DAY_0)
    _log(client, "bad", day_num=0, difficulty="Medium", hint="Approach", time_minutes=20)
    pid = _pid(app, "Prob bad")
    fixed_clock.set_date(_day(7))
    assert client.post(f"/rematches/{pid}", data={"hint_category": "Magic"}).status_code == 400


# ---------------------------------------------------------------------------
# Streaks, freezes, and idle reset edge cases
# ---------------------------------------------------------------------------

def test_frozen_day_keeps_streak_without_incrementing_it(app, client, fixed_clock):
    # Days 0, 1, 2 met (streak 3, freeze 1)
    for d in (0, 1, 2):
        _log(client, f"d{d}a", day_num=d, difficulty="Medium", hint="None", time_minutes=20)
        _log(client, f"d{d}b", day_num=d, difficulty="Medium", hint="None", time_minutes=20)
    # Day 3 missed (freeze consumed -> streak stays 3, freezes 0)
    # Day 4 met -> streak should become 4, NOT 5!
    _log(client, "d4a", day_num=4, difficulty="Medium", hint="None", time_minutes=20)
    _log(client, "d4b", day_num=4, difficulty="Medium", hint="None", time_minutes=20)

    fixed_clock.set_date(_day(4))
    state = _state(app)
    assert state["streak"] == 4
    assert state["freezes"] == 0
    assert state["frozen_dates"] == [_day(3).isoformat()]


def test_today_does_not_count_as_missed_before_midnight(app, client, fixed_clock):
    _log(client, "d0a", day_num=0, difficulty="Medium", hint="None", time_minutes=20)
    _log(client, "d0b", day_num=0, difficulty="Medium", hint="None", time_minutes=20)

    # On Day 1 with 0 XP so far: freeze must NOT be consumed yet
    fixed_clock.set_date(_day(1))
    state = _state(app)
    assert state["streak"] == 1
    assert state["freezes"] == 1


def test_rematch_win_xp_counts_toward_daily_goal(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    _log(client, "boss-e", day_num=0, difficulty="Easy", hint="Approach", time_minutes=10)
    pid = _pid(app, "Prob boss-e")

    fixed_clock.set_date(_day(7))
    # 1 unhinted Hard (130 XP) + 1 Easy rematch win (10 XP) = 140 XP -> goal met!
    _log(client, "h-day7", day_num=7, difficulty="Hard", hint="None", time_minutes=50)
    client.post(f"/rematches/{pid}", data={"hint_category": "None"})

    state = _state(app)
    assert state["today_xp"] == 140
    assert state["daily_goal_met"] is True
    assert state["streak"] == 1


def test_freeze_milestone_recurs_at_day_60_after_spending_one(app, client, fixed_clock):
    # Meet goal Days 0..29 (streak 30, freezes 3)
    for d in range(30):
        _log(client, f"r{d}a", day_num=d, difficulty="Medium", hint="None", time_minutes=20)
        _log(client, f"r{d}b", day_num=d, difficulty="Medium", hint="None", time_minutes=20)
    # Miss Day 30 (uses 1 freeze -> freezes 2, streak stays 30)
    # Meet goal Days 31..60 (30 more active days -> streak 60 on Day 60 -> earns +1 back => freezes 3!)
    for d in range(31, 61):
        _log(client, f"r{d}a", day_num=d, difficulty="Medium", hint="None", time_minutes=20)
        _log(client, f"r{d}b", day_num=d, difficulty="Medium", hint="None", time_minutes=20)

    fixed_clock.set_date(_day(60))
    state = _state(app)
    assert state["streak"] == 60
    assert state["freezes"] == 3


def test_idle_penalty_resets_after_new_activity(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    # 400 XP no-boss start on Day 0: 2 Hard (40m -> 300) + 1 Medium (20m -> 70) + 1 Easy (10m -> 30) = 400
    _log(client, "h1", day_num=0, difficulty="Hard", hint="None", time_minutes=40)
    _log(client, "h2", day_num=0, difficulty="Hard", hint="None", time_minutes=40)
    _log(client, "m1", day_num=0, difficulty="Medium", hint="None", time_minutes=20)
    _log(client, "e1", day_num=0, difficulty="Easy", hint="None", time_minutes=10)

    # Idle Days 1..9 -> penalty on Day 8 (-60) and Day 9 (-60) = -120 => 280 XP
    # Solve Easy on Day 10 (+30 => 310 XP), resets idle clock
    _log(client, "e10", day_num=10, difficulty="Easy", hint="None", time_minutes=10)

    # Day 17 (7 idle days after Day 10): NO new penalty
    fixed_clock.set_date(_day(17))
    assert _state(app)["total_xp"] == 310

    # Day 18 (8th idle day after Day 10): -60 XP => 250 XP
    fixed_clock.set_date(_day(18))
    assert _state(app)["total_xp"] == 250


# ---------------------------------------------------------------------------
# XP, Topic Levels, Ranks, Unlocks, and Badges edge cases
# ---------------------------------------------------------------------------

def test_easy_rematch_win_counts_toward_basic_topic_level(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    for i in range(4):
        _log(client, f"e-{i}", difficulty="Easy", hint="None", time_minutes=10, topic="Hashing")
    _log(client, "e-app", difficulty="Easy", hint="Approach", time_minutes=10, topic="Hashing")
    assert _state(app)["topics"]["Hashing"]["level"] == "None"

    fixed_clock.set_date(_day(7))
    client.post(f"/rematches/{_pid(app, 'Prob e-app')}", data={"hint_category": "Pattern nudge"})
    assert _state(app)["topics"]["Hashing"]["level"] == "Basic"


def test_few_easy_topic_mediums_count_toward_both_basic_and_intermediate(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    # 3 unhinted Mediums in Sliding Window (few-Easy) -> satisfies BOTH Basic and Intermediate!
    for i in range(3):
        _log(client, f"sw-n-{i}", difficulty="Medium", hint="None", time_minutes=20, topic="Sliding Window")
    assert _state(app)["topics"]["Sliding Window"]["level"] == "Intermediate"

    # 3 Pattern-nudge Mediums in DP Grid (few-Easy) -> Basic, NOT Intermediate
    for i in range(3):
        _log(client, f"dp-p-{i}", difficulty="Medium", hint="Pattern nudge", time_minutes=20, topic="DP Grid")
    assert _state(app)["topics"]["DP Grid"]["level"] == "Basic"


def test_multi_topic_medium_counts_once_for_rank_medium_count(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    _log(client, "mt", difficulty="Medium", hint="None", time_minutes=20, topic="Hashing", other_topics=["Two Pointers", "Sliding Window"])
    state = _state(app)
    assert state["rank_counts"]["medium"] == 1
    assert state["topics"]["Hashing"]["medium_no_hint"] == 1
    assert state["topics"]["Two Pointers"]["medium_no_hint"] == 1
    assert state["topics"]["Sliding Window"]["medium_no_hint"] == 1


def test_hard_count_excludes_full_solution_and_rematch_upgrades_medium_count(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    _log(client, "h-ok", difficulty="Hard", hint="Approach", time_minutes=30)
    _log(client, "h-full", difficulty="Hard", hint="Full solution", time_minutes=30)
    _log(client, "m-full", difficulty="Medium", hint="Full solution", time_minutes=20)

    s0 = _state(app)
    assert s0["rank_counts"]["hard"] == 1
    assert s0["rank_counts"]["medium"] == 0

    # Win rematch on full-solution Medium -> upgrades effective hint, now counts toward rank Medium!
    fixed_clock.set_date(_day(7))
    client.post(f"/rematches/{_pid(app, 'Prob m-full')}", data={"hint_category": "Pattern nudge"})
    assert _state(app)["rank_counts"]["medium"] == 1


def test_all_rank_boundaries_require_every_column():
    assert evaluate_rank(1500, 25, 2, 4, 2, 0)["rank"] == "C"
    assert evaluate_rank(1500, 25, 1, 4, 2, 0)["rank"] == "D"
    assert evaluate_rank(3500, 50, 5, 8, 5, 0)["rank"] == "B"
    assert evaluate_rank(3500, 50, 5, 8, 4, 0)["rank"] == "C"
    assert evaluate_rank(6000, 80, 12, 11, 9, 0)["rank"] == "A"
    assert evaluate_rank(9000, 110, 20, 15, 13, 1)["rank"] == "S"
    assert evaluate_rank(13000, 140, 35, 20, 18, 3)["rank"] == "SS"
    assert evaluate_rank(19000, 180, 60, 30, 27, 8)["rank"] == "SSS"
    assert evaluate_rank(19000, 180, 60, 30, 27, 7)["rank"] == "SS"


def test_google_badge_requires_at_least_one_advanced_dp_topic(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    # Build all cumulative company badge topics at Intermediate:
    # Arrays, Hashing, Two Pointers, Sliding Window, Binary Search, Linked Lists, Stacks,
    # Binary Trees, BST, Heaps, BFS, DFS, Greedy, Backtracking, DP Basics, DP 1D, DP Grid,
    # DP Knapsack, DP Subsequences, Topological Sort, Union-Find, Shortest Paths, Tries
    needed_inter = [
        "Arrays & Strings", "Hashing", "Two Pointers", "Sliding Window",
        "Binary Search", "Linked Lists", "Stacks",
        "Binary Trees", "BST", "Heaps",
        "BFS", "DFS", "Greedy",
        "Backtracking", "DP Basics", "DP 1D", "DP Grid",
        "DP Knapsack", "DP Subsequences",
        "Topological Sort", "Union-Find", "Shortest Paths",
        "Tries",
    ]
    few_easy = {"Sliding Window", "Backtracking", "DP Grid", "DP Knapsack", "DP Subsequences", "Topological Sort", "Union-Find", "Shortest Paths", "Tries"}

    for idx, t in enumerate(needed_inter):
        if t not in few_easy:
            for e in range(5):
                _log(client, f"g-e-{idx}-{e}", difficulty="Easy", hint="None", time_minutes=10, topic=t)
        for m in range(3):
            _log(client, f"g-m-{idx}-{m}", difficulty="Medium", hint="None", time_minutes=20, topic=t)

    # Make 5 NON-DP topics Advanced (3 Hards each)
    non_dp_adv = ["Arrays & Strings", "Hashing", "Two Pointers", "Binary Search", "BFS"]
    for idx, t in enumerate(non_dp_adv):
        for h in range(3):
            _log(client, f"g-h-{idx}-{h}", difficulty="Hard", hint="None", time_minutes=30, topic=t)

    # Top up Mediums to >= 160 and Hards to >= 55
    cur_m = _state(app)["rank_counts"]["medium"]
    for i in range(max(0, 160 - cur_m)):
        _log(client, f"g-topm-{i}", difficulty="Medium", hint="None", time_minutes=20, topic="Math")
    cur_h = _state(app)["rank_counts"]["hard"]
    for i in range(max(0, 55 - cur_h)):
        _log(client, f"g-toph-{i}", difficulty="Hard", hint="None", time_minutes=30, topic="Math")

    # 5 Advanced non-DP, 0 Advanced DP -> Google still LOCKED!
    s_no_dp = _state(app)
    google_no_dp = next(b for b in s_no_dp["company_badges"] if b["name"] == "Google")
    assert google_no_dp["earned"] is False
    assert any("DP" in m for m in google_no_dp["missing"])

    # Make DP Basics Advanced (3 Hards) -> Google EARNED!
    for h in range(3):
        _log(client, f"g-dp-{h}", difficulty="Hard", hint="None", time_minutes=30, topic="DP Basics")
    s_with_dp = _state(app)
    google_with_dp = next(b for b in s_with_dp["company_badges"] if b["name"] == "Google")
    assert google_with_dp["earned"] is True


def test_foundation_stone_tree_badge_requires_all_6_level_1_topics(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    level_1 = ["Arrays & Strings", "Hashing", "Two Pointers", "Sliding Window", "Prefix Sums", "Binary Search"]
    for idx, t in enumerate(level_1[:5]):
        if t == "Sliding Window":
            for m in range(3):
                _log(client, f"fs-sw-{m}", difficulty="Medium", hint="None", time_minutes=20, topic=t)
        else:
            for e in range(5):
                _log(client, f"fs-{idx}-{e}", difficulty="Easy", hint="None", time_minutes=10, topic=t)

    s5 = _state(app)
    fs5 = next(b for b in s5["tree_badges"] if b["name"] == "Foundation Stone")
    assert fs5["earned"] is False
    assert "Binary Search" in fs5["missing"][0]

    for e in range(5):
        _log(client, f"fs-bs-{e}", difficulty="Easy", hint="None", time_minutes=10, topic="Binary Search")
    fs6 = next(b for b in _state(app)["tree_badges"] if b["name"] == "Foundation Stone")
    assert fs6["earned"] is True


# ---------------------------------------------------------------------------
# Validation, CSV, Backup/Restore, Security, and Edit edge cases
# ---------------------------------------------------------------------------

def test_edit_cannot_duplicate_another_problems_link_but_can_keep_own(app, client):
    _log(client, 1, name="One")
    _log(client, 2, name="Two")
    pid2 = _pid(app, "Two")

    # Changing Two's link to One's link (with ?q=x) must be refused
    dup = client.post(
        f"/problems/{pid2}/edit",
        data={
            "name": "Two",
            "link": "https://leetcode.com/problems/prob-1/?q=x",
            "difficulty": "Medium",
            "main_topic": "Hashing",
            "other_topics": [],
            "time_minutes": "20",
            "hint_category": "None",
            "notes": "",
            "date": DAY_0.isoformat(),
        },
    )
    assert dup.status_code == 400

    # Keeping its own link succeeds
    same = client.post(
        f"/problems/{pid2}/edit",
        data={
            "name": "Two Renamed",
            "link": "https://leetcode.com/problems/prob-2/description/",
            "difficulty": "Medium",
            "main_topic": "Hashing",
            "other_topics": [],
            "time_minutes": "0",
            "hint_category": "None",
            "notes": "",
            "date": DAY_0.isoformat(),
        },
        follow_redirects=True,
    )
    assert same.status_code == 200
    assert "Two Renamed" in same.get_data(as_text=True)


def test_invalid_time_text_and_invalid_date_refused(client):
    r_time = client.post(
        "/log",
        data={
            "name": "Bad Time",
            "link": "https://leetcode.com/problems/bad-time/",
            "difficulty": "Easy",
            "main_topic": "Hashing",
            "other_topics": [],
            "time_minutes": "abc",
            "hint_category": "None",
            "notes": "",
            "date": DAY_0.isoformat(),
        },
    )
    assert r_time.status_code == 400
    assert "time" in r_time.get_data(as_text=True).lower()

    r_date = client.post(
        "/log",
        data={
            "name": "Bad Date",
            "link": "https://leetcode.com/problems/bad-date/",
            "difficulty": "Easy",
            "main_topic": "Hashing",
            "other_topics": [],
            "time_minutes": "10",
            "hint_category": "None",
            "notes": "",
            "date": "not-a-date",
        },
    )
    assert r_date.status_code == 400
    assert "date" in r_date.get_data(as_text=True).lower()


def test_edit_topics_recalculates_old_and_new_topics(app, client):
    _log(client, "mv", difficulty="Easy", hint="None", time_minutes=10, topic="Hashing")
    pid = _pid(app, "Prob mv")
    assert _state(app)["topics"]["Hashing"]["easy_qualifying"] == 1
    assert _state(app)["topics"]["Two Pointers"]["easy_qualifying"] == 0

    client.post(
        f"/problems/{pid}/edit",
        data={
            "name": "Prob mv",
            "link": "https://leetcode.com/problems/prob-mv/",
            "difficulty": "Easy",
            "main_topic": "Two Pointers",
            "other_topics": ["Two Pointers"],  # duplicate of main topic should be deduped safely
            "time_minutes": "10",
            "hint_category": "None",
            "notes": "",
            "date": DAY_0.isoformat(),
        },
    )
    state = _state(app)
    assert state["topics"]["Hashing"]["easy_qualifying"] == 0
    assert state["topics"]["Two Pointers"]["easy_qualifying"] == 1


def test_real_csv_deduplicates_string_array_and_preserves_quotes(app, client):
    csv_text = REAL_CSV_PATH.read_text(encoding="utf-8")
    client.post("/import", data={"action": "confirm", "csv_text": csv_text})

    with app.app_context():
        conn = get_connection()
        iso = conn.execute("SELECT id FROM problem WHERE name = 'Isomorphic Strings'").fetchone()
        topics = [
            r["topic"]
            for r in conn.execute("SELECT topic FROM problem_topic WHERE problem_id = ?", (iso["id"],)).fetchall()
        ]
        assert topics == ["Arrays & Strings"]

        sudoku = conn.execute("SELECT notes FROM problem WHERE name = 'Valid Sudoku'").fetchone()
        assert '"ro"' in sudoku["notes"] and '"col"' in sudoku["notes"] and '"box"' in sudoku["notes"]


def test_csv_with_in_file_duplicate_imports_once_and_missing_header_rejected(app, client):
    dup_csv = (
        "Sr. No.,Name,Difficulty,Revision Rate,Link,Notes,Topic\n"
        "1,A,Easy,Just See Notes,https://leetcode.com/problems/same/,n,Kadane\u2019s\n"
        "2,A dup,Easy,Just See Notes,https://leetcode.com/problems/same/description/?q=1,n,Matrix\n"
    )
    r = client.post("/import", data={"action": "confirm", "csv_text": dup_csv})
    assert r.status_code == 302
    with app.app_context():
        rows = get_connection().execute("SELECT name FROM problem").fetchall()
        assert len(rows) == 1

    no_hdr = "Name,Difficulty\nTwo Sum,Easy\n"
    r_bad = client.post("/import", data={"action": "confirm", "csv_text": no_hdr})
    assert r_bad.status_code == 400


def test_corrupted_json_restore_rolls_back_and_preserves_existing_data(app, client):
    _log(client, "keep", name="Keep Me")
    bad_json = b'{"version": 1, "tables": {"problem": [{"id": 1}]}}'
    resp = client.post(
        "/restore",
        data={"backup_file": (io.BytesIO(bad_json), "bad.json")},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 400

    with app.app_context():
        names = [r["name"] for r in get_connection().execute("SELECT name FROM problem").fetchall()]
    assert names == ["Keep Me"]


def test_empty_csv_export_has_header_only_and_xss_is_escaped(client):
    exp = client.get("/export/logs.csv")
    assert exp.status_code == 200
    rows = list(csv.reader(io.StringIO(exp.get_data(as_text=True))))
    assert len(rows) == 1
    assert rows[0][0] == "Name"

    _log(client, "xss", name="<script>alert(1)</script>", notes="<b>bold</b>")
    hist = client.get("/history").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in hist
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in hist
    assert "&lt;b&gt;bold&lt;/b&gt;" in hist


def test_edit_404_and_invalid_few_easy_topics_ignored(app, client):
    assert client.get("/problems/99999/edit").status_code == 404
    client.post(
        "/skill-tree/few-easy",
        data={"few_easy_topics": ["Hashing", "Not A Real Topic"]},
    )
    with app.app_context():
        row = get_connection().execute("SELECT value FROM setting WHERE key = 'few_easy_topics'").fetchone()
        assert json.loads(row["value"]) == ["Hashing"]
