from datetime import date, timedelta
from pathlib import Path

from app.db import get_connection
from app.engine import replay_state


PROJECT_ROOT = Path(__file__).resolve().parent.parent
REAL_CSV_PATH = PROJECT_ROOT / "DSA Sheet - Leetcode.csv"
DAY_0 = date(2026, 1, 1)


def _day(n: int) -> date:
    return DAY_0 + timedelta(days=n)


def _log(client, idx, *, day_num=0, difficulty="Medium", hint="None", time_minutes=20, topic="Hashing", other_topics=None):
    resp = client.post(
        "/log",
        data={
            "name": f"Prob {idx}",
            "link": f"https://leetcode.com/problems/prob-{idx}/",
            "difficulty": difficulty,
            "main_topic": topic,
            "other_topics": other_topics or [],
            "time_minutes": str(time_minutes),
            "hint_category": hint,
            "notes": "",
            "date": _day(day_num).isoformat(),
        },
    )
    assert resp.status_code == 302


def _state(app):
    with app.app_context():
        return replay_state(get_connection(), app.extensions["clock"].today())


def _make_basic(client, topic, prefix):
    for i in range(5):
        _log(client, f"{prefix}-e-{i}", difficulty="Easy", hint="None", time_minutes=10, topic=topic)


def _make_intermediate(client, topic, prefix):
    _make_basic(client, topic, prefix)
    for i in range(3):
        _log(client, f"{prefix}-m-{i}", difficulty="Medium", hint="None", time_minutes=20, topic=topic)


def test_rank_d_at_600_xp_10_medium_2_basic_and_e_at_599(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    # 2 Basic topics (5 Easy None each = 10 Easy = 300 XP)
    _make_basic(client, "Arrays & Strings", "as")
    _make_basic(client, "Hashing", "ha")
    # 10 Mediums: 6 None (420) -> total 720, wait we want exactly 600 XP or test 599 vs 600
    # Use 10 Mediums with Pattern nudge (45 * 10 = 450 XP) -> 300 + 450 = 750.
    # For exact 599/600: 10 Mediums with Approach (22*10=220) + 10 Easy (300) = 520, too low.
    # Better: unit-check rank computation directly via replay with exact XP using 10 Medium + 2 Basic
    # And also log a real scenario meeting D threshold!
    from app.engine import evaluate_rank

    assert evaluate_rank(600, 10, 0, 2, 0, 0)["rank"] == "D"
    assert evaluate_rank(599, 10, 0, 2, 0, 0)["rank"] == "E"
    assert evaluate_rank(9000, 110, 20, 15, 13, 0)["rank"] == "A"
    assert evaluate_rank(9000, 110, 20, 15, 13, 1)["rank"] == "S"

    # Real logged end-to-end check for Rank D
    for i in range(10):
        _log(client, f"m-{i}", difficulty="Medium", hint="Pattern nudge", time_minutes=20, topic="Two Pointers")
    state = _state(app)
    assert state["total_xp"] >= 600
    assert state["rank_counts"]["medium"] == 10
    assert state["rank_counts"]["basic"] >= 2
    assert state["rank"] == "D"


def test_medium_count_excludes_full_solution(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    for i in range(9):
        _log(client, f"m-{i}", difficulty="Medium", hint="None", time_minutes=20)
    _log(client, "m-full", difficulty="Medium", hint="Full solution", time_minutes=20)

    state = _state(app)
    assert state["rank_counts"]["medium"] == 9


def test_penalty_drops_rank_but_keeps_levels_and_badges(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    # Build Rank D + Level 2 unlock + Spark? Let's hit Rank D (2 Basic, 10 Medium, >= 600 XP)
    _make_basic(client, "Arrays & Strings", "as")
    _make_basic(client, "Hashing", "ha")
    for i in range(10):
        _log(client, f"m-{i}", difficulty="Medium", hint="Pattern nudge", time_minutes=20, topic="Two Pointers")

    # Wait: Two Pointers has 10 Mediums (not few-Easy), Arrays & Strings Basic, Hashing Basic
    # Make Prefix Sums Basic too so Level 2 unlocks (3 from level 1 + 10 Medium)!
    _make_basic(client, "Prefix Sums", "ps")

    s0 = _state(app)
    assert s0["rank"] == "D"
    assert s0["unlocked_levels"][2] is True
    assert s0["topics"]["Arrays & Strings"]["level"] == "Basic"

    # Stay idle long enough for XP to fall below 600 -> Rank drops to E, level 2 & Basic stay!
    fixed_clock.set_date(_day(20))
    s20 = _state(app)
    assert s20["total_xp"] < 600
    assert s20["rank"] == "E"
    assert s20["unlocked_levels"][2] is True
    assert s20["topics"]["Arrays & Strings"]["level"] == "Basic"


def test_level_2_unlocks_at_10th_medium_and_locked_topic_progress_shows(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    _make_basic(client, "Arrays & Strings", "as")
    _make_basic(client, "Hashing", "ha")
    _make_basic(client, "Two Pointers", "tp")

    # Log 1 Easy in locked Level 2 topic "Sorting"
    _log(client, "sort-locked", difficulty="Easy", hint="None", time_minutes=10, topic="Sorting")

    # 9 Mediums -> Level 2 still locked
    for i in range(9):
        _log(client, f"m-{i}", difficulty="Medium", hint="None", time_minutes=20, topic="Binary Search")

    s_before = _state(app)
    assert s_before["unlocked_levels"][2] is False
    # Progress in Sorting is saved even while locked
    assert s_before["topics"]["Sorting"]["easy_qualifying"] == 1

    # Add 10th Medium -> Level 2 unlocks and earlier Sorting progress appears
    _log(client, "m-9", difficulty="Medium", hint="None", time_minutes=20, topic="Binary Search")
    s_after = _state(app)
    assert s_after["unlocked_levels"][2] is True
    assert s_after["topics"]["Sorting"]["easy_qualifying"] == 1


def test_jpmorgan_badge_locked_at_29_medium_earned_at_30(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    # JPMorgan requires Arrays & Strings, Hashing, Two Pointers, Sliding Window at Intermediate + 30 Medium
    _make_intermediate(client, "Arrays & Strings", "as")   # 3M
    _make_intermediate(client, "Hashing", "ha")            # 3M
    _make_intermediate(client, "Two Pointers", "tp")       # 3M
    # Sliding Window is few-Easy: 3 Medium no-hint => Intermediate!
    for i in range(3):
        _log(client, f"sw-{i}", difficulty="Medium", hint="None", time_minutes=20, topic="Sliding Window")
    # Currently 12 Mediums; add 17 more -> 29 total
    for i in range(17):
        _log(client, f"extra-{i}", difficulty="Medium", hint="None", time_minutes=20, topic="Binary Search")

    s29 = _state(app)
    jp29 = next(b for b in s29["company_badges"] if b["name"] == "JPMorgan Chase")
    assert jp29["earned"] is False
    assert s29["rank_counts"]["medium"] == 29

    # Add 30th Medium
    _log(client, "extra-17", difficulty="Medium", hint="None", time_minutes=20, topic="Binary Search")
    s30 = _state(app)
    jp30 = next(b for b in s30["company_badges"] if b["name"] == "JPMorgan Chase")
    assert jp30["earned"] is True


def test_streak_badge_stays_after_streak_resets(app, client, fixed_clock):
    for d in range(7):
        _log(client, f"s-{d}-a", day_num=d, difficulty="Medium", hint="None", time_minutes=20)
        _log(client, f"s-{d}-b", day_num=d, difficulty="Medium", hint="None", time_minutes=20)

    fixed_clock.set_date(_day(6))
    s6 = _state(app)
    spark6 = next(b for b in s6["streak_badges"] if b["name"] == "Spark")
    assert spark6["earned"] is True

    # Reset streak
    fixed_clock.set_date(_day(20))
    s20 = _state(app)
    assert s20["streak"] == 0
    spark20 = next(b for b in s20["streak_badges"] if b["name"] == "Spark")
    assert spark20["earned"] is True


def test_import_real_csv_rank_e_then_win_15_easy_rematches_gives_rank_d(app, client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    csv_text = REAL_CSV_PATH.read_text(encoding="utf-8")
    resp = client.post("/import", data={"action": "confirm", "csv_text": csv_text})
    assert resp.status_code == 302

    s0 = _state(app)
    assert s0["total_xp"] == 760
    assert s0["rank"] == "E"
    assert len(s0["bosses"]) == 38

    # Win all 15 Easy rematches on their due dates with no hint
    easy_bosses = [b for b in s0["bosses"] if b["difficulty"] == "Easy"]
    assert len(easy_bosses) == 15

    for b in sorted(easy_bosses, key=lambda x: (x["due_date"], x["problem_id"])):
        due = date.fromisoformat(b["due_date"])
        fixed_clock.set_date(due)
        r = client.post(f"/rematches/{b['problem_id']}", data={"hint_category": "None"})
        assert r.status_code == 302

    # Move clock to the latest Easy due date
    latest_due = max(date.fromisoformat(b["due_date"]) for b in easy_bosses)
    fixed_clock.set_date(latest_due)

    s_after = _state(app)
    assert s_after["topics"]["Arrays & Strings"]["level"] == "Basic"
    assert s_after["topics"]["Two Pointers"]["level"] == "Basic"
    assert s_after["rank_counts"]["basic"] >= 2
    assert s_after["rank_counts"]["medium"] >= 10
    assert s_after["total_xp"] >= 600
    assert s_after["rank"] == "D"
