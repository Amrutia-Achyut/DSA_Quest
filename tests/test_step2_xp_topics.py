from datetime import date
import json

from app.db import get_connection
from app.engine import calculate_attempt_xp, replay_state


def _log_problem(client, idx, *, difficulty="Easy", hint="None", main_topic="Arrays & Strings", other_topics=None, time_minutes="15", log_date="2026-01-01"):
    payload = {
        "name": f"Problem {idx}",
        "link": f"https://leetcode.com/problems/problem-{idx}/",
        "difficulty": difficulty,
        "main_topic": main_topic,
        "other_topics": other_topics or [],
        "time_minutes": "" if time_minutes is None else str(time_minutes),
        "hint_category": hint,
        "notes": "",
        "date": log_date,
    }
    resp = client.post("/log", data=payload)
    assert resp.status_code == 302, resp.get_data(as_text=True)


def _state(app):
    with app.app_context():
        return replay_state(get_connection(), app.extensions["clock"].today())


# --- XP rules ---

def test_xp_table_and_speed_bonus_cases(app, client):
    assert calculate_attempt_xp("Easy", "None", 10) == 30
    assert calculate_attempt_xp("Easy", "Full solution", 10) == 0
    assert calculate_attempt_xp("Medium", "Approach", 20) == 22
    assert calculate_attempt_xp("Hard", "None", 45) == 150
    assert calculate_attempt_xp("Hard", "None", 46) == 130
    assert calculate_attempt_xp("Hard", "Pattern nudge", 30) == 80
    # Imports never receive speed bonus
    assert calculate_attempt_xp("Hard", "None", 30, attempt_type="import") == 130
    # Blank time never crashes and gets no speed bonus
    assert calculate_attempt_xp("Hard", "None", None) == 130

    # End-to-end replay check
    _log_problem(client, 1, difficulty="Easy", hint="None", time_minutes=10)
    _log_problem(client, 2, difficulty="Easy", hint="Full solution", time_minutes=10)
    _log_problem(client, 3, difficulty="Medium", hint="Approach", time_minutes=20)
    _log_problem(client, 4, difficulty="Hard", hint="None", time_minutes=45)
    _log_problem(client, 5, difficulty="Hard", hint="None", time_minutes=46)
    _log_problem(client, 6, difficulty="Hard", hint="Pattern nudge", time_minutes=30)

    state = _state(app)
    assert state["total_xp"] == 30 + 0 + 22 + 150 + 130 + 80


def test_two_topics_xp_counted_once_both_progress(app, client):
    _log_problem(
        client,
        1,
        difficulty="Easy",
        hint="None",
        main_topic="Arrays & Strings",
        other_topics=["Hashing"],
        time_minutes=10,
    )
    state = _state(app)
    assert state["total_xp"] == 30
    assert state["topics"]["Arrays & Strings"]["easy_qualifying"] == 1
    assert state["topics"]["Hashing"]["easy_qualifying"] == 1


# --- Topic level rules ---

def test_basic_with_5_easy_pattern_nudge(app, client):
    for i in range(5):
        _log_problem(client, i, difficulty="Easy", hint="Pattern nudge", main_topic="Hashing")
    assert _state(app)["topics"]["Hashing"]["level"] == "Basic"


def test_not_basic_with_4_easy_none_and_1_approach(app, client):
    for i in range(4):
        _log_problem(client, i, difficulty="Easy", hint="None", main_topic="Hashing")
    _log_problem(client, 99, difficulty="Easy", hint="Approach", main_topic="Hashing")
    assert _state(app)["topics"]["Hashing"]["level"] == "None"


def test_intermediate_with_basic_plus_3_medium_none(app, client):
    for i in range(5):
        _log_problem(client, f"e{i}", difficulty="Easy", hint="None", main_topic="Hashing")
    for i in range(3):
        _log_problem(client, f"m{i}", difficulty="Medium", hint="None", main_topic="Hashing")
    assert _state(app)["topics"]["Hashing"]["level"] == "Intermediate"


def test_not_intermediate_with_2_medium_none_and_2_nudge(app, client):
    for i in range(5):
        _log_problem(client, f"e{i}", difficulty="Easy", hint="None", main_topic="Hashing")
    for i in range(2):
        _log_problem(client, f"mn{i}", difficulty="Medium", hint="None", main_topic="Hashing")
    for i in range(2):
        _log_problem(client, f"mp{i}", difficulty="Medium", hint="Pattern nudge", main_topic="Hashing")
    assert _state(app)["topics"]["Hashing"]["level"] == "Basic"


def test_intermediate_with_2_medium_none_and_3_nudge(app, client):
    for i in range(5):
        _log_problem(client, f"e{i}", difficulty="Easy", hint="None", main_topic="Hashing")
    for i in range(2):
        _log_problem(client, f"mn{i}", difficulty="Medium", hint="None", main_topic="Hashing")
    for i in range(3):
        _log_problem(client, f"mp{i}", difficulty="Medium", hint="Pattern nudge", main_topic="Hashing")
    assert _state(app)["topics"]["Hashing"]["level"] == "Intermediate"


def test_advanced_with_intermediate_plus_3_hard_nudge(app, client):
    for i in range(5):
        _log_problem(client, f"e{i}", difficulty="Easy", hint="None", main_topic="Hashing")
    for i in range(3):
        _log_problem(client, f"m{i}", difficulty="Medium", hint="None", main_topic="Hashing")
    for i in range(3):
        _log_problem(client, f"h{i}", difficulty="Hard", hint="Pattern nudge", main_topic="Hashing")
    assert _state(app)["topics"]["Hashing"]["level"] == "Advanced"


def test_not_advanced_without_intermediate(app, client):
    for i in range(3):
        _log_problem(client, f"h{i}", difficulty="Hard", hint="None", main_topic="Hashing")
    assert _state(app)["topics"]["Hashing"]["level"] == "None"


def test_backtracking_3_medium_nudge_is_basic(app, client):
    for i in range(3):
        _log_problem(client, f"b{i}", difficulty="Medium", hint="Pattern nudge", main_topic="Backtracking")
    assert _state(app)["topics"]["Backtracking"]["level"] == "Basic"


def test_few_easy_list_is_editable_via_setting(app, client):
    for i in range(3):
        _log_problem(client, f"h{i}", difficulty="Medium", hint="Pattern nudge", main_topic="Hashing")
    assert _state(app)["topics"]["Hashing"]["level"] == "None"

    with app.app_context():
        conn = get_connection()
        conn.execute(
            "INSERT OR REPLACE INTO setting (key, value) VALUES (?, ?)",
            ("few_easy_topics", json.dumps(["Hashing"])),
        )
        conn.commit()
    assert _state(app)["topics"]["Hashing"]["level"] == "Basic"


def test_edit_hint_from_none_to_full_recalculates_xp_and_topic_level(app, client):
    for i in range(5):
        _log_problem(client, i, difficulty="Easy", hint="None", main_topic="Arrays & Strings")

    state_before = _state(app)
    assert state_before["total_xp"] == 150
    assert state_before["topics"]["Arrays & Strings"]["level"] == "Basic"

    with app.app_context():
        pid = get_connection().execute("SELECT id FROM problem WHERE name='Problem 0'").fetchone()["id"]

    resp = client.post(
        f"/problems/{pid}/edit",
        data={
            "name": "Problem 0",
            "link": "https://leetcode.com/problems/problem-0/",
            "difficulty": "Easy",
            "main_topic": "Arrays & Strings",
            "other_topics": [],
            "time_minutes": "15",
            "hint_category": "Full solution",
            "notes": "",
            "date": "2026-01-01",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200

    state_after = _state(app)
    assert state_after["total_xp"] == 120
    assert state_after["topics"]["Arrays & Strings"]["level"] == "None"
