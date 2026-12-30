from datetime import date

from app import create_app
from app.clock import FixedClock
from app.db import get_connection, normalize_link


VALID_PAYLOAD = {
    "name": "Two Sum",
    "link": "https://leetcode.com/problems/two-sum/",
    "difficulty": "Easy",
    "main_topic": "Arrays & Strings",
    "other_topics": ["Hashing"],
    "time_minutes": "15",
    "hint_category": "None",
    "notes": "Hash map single pass.",
    "date": "2026-01-01",
}


def _make_app(db_path, today=date(2026, 1, 1)):
    return create_app(
        clock=FixedClock(today),
        config_overrides={"TESTING": True, "DB_PATH": str(db_path)},
    )


def test_tables_created(app):
    """All five required tables exist after app initialization."""
    with app.app_context():
        conn = get_connection()
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        table_names = {r["name"] for r in rows}
    expected = {"problem", "problem_topic", "attempt", "rematch", "setting"}
    assert expected.issubset(table_names)


def test_normalize_link_strips_query_and_description():
    assert (
        normalize_link("https://leetcode.com/problems/two-sum/?q=abc")
        == "https://leetcode.com/problems/two-sum/"
    )
    assert (
        normalize_link("https://leetcode.com/problems/two-sum/description/?envType=study-plan")
        == "https://leetcode.com/problems/two-sum/"
    )
    assert (
        normalize_link("  https://leetcode.com/problems/two-sum  ")
        == "https://leetcode.com/problems/two-sum/"
    )


def test_log_problem_persists_across_restart(db_path):
    """Log a problem, restart the app pointing to the same DB, and verify it is still there."""
    app1 = _make_app(db_path)
    client1 = app1.test_client()

    resp = client1.post("/log", data=VALID_PAYLOAD, follow_redirects=True)
    assert resp.status_code == 200
    assert "Two Sum" in resp.get_data(as_text=True)

    # Restart app with the same database file
    app2 = _make_app(db_path)
    client2 = app2.test_client()
    history_resp = client2.get("/history")
    assert history_resp.status_code == 200
    html = history_resp.get_data(as_text=True)
    assert "Two Sum" in html
    assert "Arrays &amp; Strings" in html
    assert "Hashing" in html


def test_duplicate_link_with_query_refused(client):
    """Logging the same link with ?q=abc added is refused as a duplicate."""
    first = client.post("/log", data=VALID_PAYLOAD, follow_redirects=False)
    assert first.status_code == 302

    dup_payload = dict(VALID_PAYLOAD)
    dup_payload["name"] = "Two Sum Duplicate"
    dup_payload["link"] = "https://leetcode.com/problems/two-sum/?q=abc"
    second = client.post("/log", data=dup_payload, follow_redirects=True)
    assert second.status_code == 400
    assert "duplicate" in second.get_data(as_text=True).lower() or "already" in second.get_data(as_text=True).lower()

    history = client.get("/history").get_data(as_text=True)
    assert "Two Sum Duplicate" not in history


def test_missing_required_fields_refused_with_field_name(client):
    """Leaving name, link, difficulty, main topic, or hint empty is refused naming the field."""
    cases = [
        ("name", "name"),
        ("link", "link"),
        ("difficulty", "difficulty"),
        ("main_topic", "main topic"),
        ("hint_category", "hint"),
    ]
    for field, expected_word in cases:
        payload = dict(VALID_PAYLOAD)
        payload[field] = ""
        resp = client.post("/log", data=payload)
        assert resp.status_code == 400, f"Expected 400 when {field} is empty"
        body = resp.get_data(as_text=True).lower()
        assert expected_word in body, f"Expected '{expected_word}' in error for empty {field}: {body}"


def test_negative_time_refused(client):
    """Entering a time of -5 minutes is refused."""
    payload = dict(VALID_PAYLOAD)
    payload["time_minutes"] = "-5"
    resp = client.post("/log", data=payload)
    assert resp.status_code == 400
    assert "time" in resp.get_data(as_text=True).lower()


def test_edit_difficulty_persists_across_restart(db_path):
    """Editing difficulty from Easy to Medium persists in history after restart."""
    app1 = _make_app(db_path)
    client1 = app1.test_client()
    client1.post("/log", data=VALID_PAYLOAD, follow_redirects=True)

    with app1.app_context():
        conn = get_connection()
        problem_id = conn.execute("SELECT id FROM problem").fetchone()["id"]

    edit_payload = dict(VALID_PAYLOAD)
    edit_payload["difficulty"] = "Medium"
    edit_payload["notes"] = "Updated note."
    resp = client1.post(f"/problems/{problem_id}/edit", data=edit_payload, follow_redirects=True)
    assert resp.status_code == 200

    # Restart app
    app2 = _make_app(db_path)
    client2 = app2.test_client()
    history_html = client2.get("/history").get_data(as_text=True)
    assert "Two Sum" in history_html
    assert "Medium" in history_html


def test_delete_log_removes_it_and_allows_readd(client, app):
    """Deleting a log removes it from history and allows its link to be added again."""
    client.post("/log", data=VALID_PAYLOAD, follow_redirects=True)
    with app.app_context():
        problem_id = get_connection().execute("SELECT id FROM problem").fetchone()["id"]

    del_resp = client.post(f"/problems/{problem_id}/delete", follow_redirects=True)
    assert del_resp.status_code == 200
    assert "Two Sum" not in del_resp.get_data(as_text=True)

    # Link can be added again
    readd_resp = client.post("/log", data=VALID_PAYLOAD, follow_redirects=False)
    assert readd_resp.status_code == 302
    assert "Two Sum" in client.get("/history").get_data(as_text=True)


def test_history_search_and_filters(client):
    """History supports searching by text and filtering by difficulty, topic, and hint."""
    client.post("/log", data=VALID_PAYLOAD)
    client.post(
        "/log",
        data={
            "name": "Number of Islands",
            "link": "https://leetcode.com/problems/number-of-islands/",
            "difficulty": "Medium",
            "main_topic": "DFS",
            "other_topics": ["BFS"],
            "time_minutes": "28",
            "hint_category": "Pattern nudge",
            "notes": "Flood fill grid.",
            "date": "2026-01-02",
        },
    )

    # Search
    res_q = client.get("/history?q=islands").get_data(as_text=True)
    assert "Number of Islands" in res_q
    assert "Two Sum" not in res_q

    # Filter by difficulty
    res_d = client.get("/history?difficulty=Medium").get_data(as_text=True)
    assert "Number of Islands" in res_d
    assert "Two Sum" not in res_d

    # Filter by secondary topic
    res_t = client.get("/history?topic=BFS").get_data(as_text=True)
    assert "Number of Islands" in res_t
    assert "Two Sum" not in res_t

    # Filter by hint
    res_h = client.get("/history?hint=None").get_data(as_text=True)
    assert "Two Sum" in res_h
    assert "Number of Islands" not in res_h


def test_log_page_renders_offline(client):
    resp = client.get("/log")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert 'src="http' not in html
    assert 'href="http' not in html
    assert "//fonts." not in html
