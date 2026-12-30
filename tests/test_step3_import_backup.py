import csv
import io
import json
from pathlib import Path

from app.db import get_connection
from app.engine import replay_state


PROJECT_ROOT = Path(__file__).resolve().parent.parent
REAL_CSV_PATH = PROJECT_ROOT / "DSA Sheet - Leetcode.csv"


def _upload_csv_bytes(data: bytes, filename: str = "import.csv"):
    return (io.BytesIO(data), filename)


def _state(app):
    with app.app_context():
        return replay_state(get_connection(), app.extensions["clock"].today())


def test_preview_real_csv_ignores_summary_and_empty_rows(client):
    csv_bytes = REAL_CSV_PATH.read_bytes()
    resp = client.post(
        "/import",
        data={
            "action": "preview",
            "csv_file": _upload_csv_bytes(csv_bytes, REAL_CSV_PATH.name),
        },
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "40 ready" in html.lower() or "40 rows" in html.lower()
    assert "0 errors" in html.lower()
    assert "Two Sum" in html
    assert "Boats to Save People" in html


def test_import_real_csv_counts_xp_and_two_sum_link(app, client):
    csv_text = REAL_CSV_PATH.read_text(encoding="utf-8")
    resp = client.post(
        "/import",
        data={"action": "confirm", "csv_text": csv_text},
        follow_redirects=True,
    )
    assert resp.status_code == 200

    with app.app_context():
        conn = get_connection()
        rows = conn.execute("SELECT name, link, difficulty FROM problem").fetchall()
        assert len(rows) == 40
        counts = {"Easy": 0, "Medium": 0, "Hard": 0}
        links_by_name = {}
        for r in rows:
            counts[r["difficulty"]] += 1
            links_by_name[r["name"]] = r["link"]

        assert counts == {"Easy": 17, "Medium": 21, "Hard": 2}
        assert links_by_name["Two Sum"] == "https://leetcode.com/problems/two-sum/"

        # All imported attempts have blank time (None) and attempt_type 'import'
        attempts = conn.execute("SELECT attempt_type, time_minutes FROM attempt").fetchall()
        assert len(attempts) == 40
        assert all(a["attempt_type"] == "import" for a in attempts)
        assert all(a["time_minutes"] is None for a in attempts)

    state = _state(app)
    assert state["total_xp"] == 760


def test_import_real_csv_twice_adds_nothing(app, client):
    csv_text = REAL_CSV_PATH.read_text(encoding="utf-8")
    r1 = client.post("/import", data={"action": "confirm", "csv_text": csv_text}, follow_redirects=True)
    assert r1.status_code == 200
    r2 = client.post("/import", data={"action": "confirm", "csv_text": csv_text}, follow_redirects=True)
    assert r2.status_code == 200

    with app.app_context():
        count = get_connection().execute("SELECT COUNT(*) AS c FROM problem").fetchone()["c"]
    assert count == 40
    assert _state(app)["total_xp"] == 760


def test_unknown_revision_rate_flagged_and_nothing_saved(app, client):
    bad_csv = (
        "Sr. No.,Name,Difficulty,Revision Rate,Link,Notes,Topic\n"
        "1,Good Problem,Easy,Just See Notes,https://leetcode.com/problems/good-one/,ok,Array\n"
        "2,Bad Problem,Easy,Sometimes maybe,https://leetcode.com/problems/bad-one/,nope,Array\n"
    )
    prev = client.post(
        "/import",
        data={
            "action": "preview",
            "csv_file": _upload_csv_bytes(bad_csv.encode("utf-8"), "bad.csv"),
        },
        content_type="multipart/form-data",
    )
    assert prev.status_code == 200
    prev_html = prev.get_data(as_text=True).lower()
    assert "sometimes maybe" in prev_html or "revision rate" in prev_html
    assert "1 error" in prev_html

    confirm = client.post(
        "/import",
        data={"action": "confirm", "csv_text": bad_csv},
    )
    assert confirm.status_code == 400

    with app.app_context():
        count = get_connection().execute("SELECT COUNT(*) AS c FROM problem").fetchone()["c"]
    assert count == 0


def test_backup_delete_all_and_restore(app, client):
    csv_text = REAL_CSV_PATH.read_text(encoding="utf-8")
    client.post("/import", data={"action": "confirm", "csv_text": csv_text})

    xp_before = _state(app)["total_xp"]
    assert xp_before == 760

    backup_resp = client.get("/export/backup.json")
    assert backup_resp.status_code == 200
    backup_bytes = backup_resp.data
    parsed = json.loads(backup_bytes.decode("utf-8"))
    assert len(parsed["tables"]["problem"]) == 40

    # Delete all data
    with app.app_context():
        conn = get_connection()
        conn.execute("DELETE FROM rematch")
        conn.execute("DELETE FROM attempt")
        conn.execute("DELETE FROM problem_topic")
        conn.execute("DELETE FROM problem")
        conn.execute("DELETE FROM setting")
        conn.commit()
    assert _state(app)["total_xp"] == 0

    # Restore backup
    restore_resp = client.post(
        "/restore",
        data={"backup_file": _upload_csv_bytes(backup_bytes, "backup.json")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert restore_resp.status_code == 200

    with app.app_context():
        count = get_connection().execute("SELECT COUNT(*) AS c FROM problem").fetchone()["c"]
    assert count == 40
    assert _state(app)["total_xp"] == xp_before


def test_export_csv_keeps_commas_in_notes_intact(client):
    client.post(
        "/log",
        data={
            "name": "Comma Note Problem",
            "link": "https://leetcode.com/problems/comma-note/",
            "difficulty": "Easy",
            "main_topic": "Arrays & Strings",
            "other_topics": ["Hashing"],
            "time_minutes": "12",
            "hint_category": "None",
            "notes": "First step, second step, third step",
            "date": "2026-01-01",
        },
    )
    client.post(
        "/log",
        data={
            "name": "Second Problem",
            "link": "https://leetcode.com/problems/second-problem/",
            "difficulty": "Medium",
            "main_topic": "Two Pointers",
            "other_topics": [],
            "time_minutes": "25",
            "hint_category": "Pattern nudge",
            "notes": "No comma here",
            "date": "2026-01-02",
        },
    )

    resp = client.get("/export/logs.csv")
    assert resp.status_code == 200
    text = resp.get_data(as_text=True)
    reader = list(csv.DictReader(io.StringIO(text)))
    assert len(reader) == 2

    by_name = {row["Name"]: row for row in reader}
    assert by_name["Comma Note Problem"]["Notes"] == "First step, second step, third step"
    assert by_name["Second Problem"]["Notes"] == "No comma here"
