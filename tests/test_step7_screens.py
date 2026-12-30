from datetime import date, timedelta

from app.db import get_connection


DAY_0 = date(2026, 1, 1)


def _day(n: int) -> date:
    return DAY_0 + timedelta(days=n)


def _log(client, idx, *, day_num=0, difficulty="Medium", hint="None", time_minutes=20, topic="Hashing"):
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
            "date": _day(day_num).isoformat(),
        },
    )
    assert resp.status_code == 302


def test_dashboard_rank_at_top_and_next_rank_progress(client):
    resp = client.get("/")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)

    # Current rank E is in the very first section inside <main>
    main_start = html.index("<main")
    rank_pos = html.index("Rank E", main_start)
    heatmap_pos = html.index("Activity Heatmap", main_start)
    assert rank_pos < heatmap_pos

    # Next rank D requirements show current / needed values
    assert "Next Rank: D" in html
    assert "0 / 600" in html
    assert "0 / 10" in html
    assert "0 / 2" in html
    assert "0 / 140" in html
    assert "Log Solve" in html


def test_logging_solve_updates_dashboard_today_xp_rank_and_heatmap(client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    _log(client, 1, day_num=0, difficulty="Medium", hint="None", time_minutes=20)

    html = client.get("/").get_data(as_text=True)
    assert "70 / 140" in html
    assert "70 / 600" in html
    assert "1 / 10" in html
    assert f"{DAY_0.isoformat()}: 70 XP" in html


def test_skill_tree_shows_distinct_states(client, fixed_clock):
    fixed_clock.set_date(DAY_0)
    # Make Hashing Advanced: 5 Easy, 3 Medium, 3 Hard (all None)
    for i in range(5):
        _log(client, f"e-{i}", difficulty="Easy", hint="None", time_minutes=10, topic="Hashing")
    for i in range(3):
        _log(client, f"m-{i}", difficulty="Medium", hint="None", time_minutes=20, topic="Hashing")
    for i in range(3):
        _log(client, f"h-{i}", difficulty="Hard", hint="None", time_minutes=30, topic="Hashing")
    # Make Arrays & Strings Basic (5 Easy)
    for i in range(5):
        _log(client, f"ae-{i}", difficulty="Easy", hint="None", time_minutes=10, topic="Arrays & Strings")
    # Make Two Pointers Intermediate (5 Easy + 3 Medium)
    for i in range(5):
        _log(client, f"te-{i}", difficulty="Easy", hint="None", time_minutes=10, topic="Two Pointers")
    for i in range(3):
        _log(client, f"tm-{i}", difficulty="Medium", hint="None", time_minutes=20, topic="Two Pointers")

    resp = client.get("/skill-tree")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)

    assert "state-basic" in html
    assert "state-intermediate" in html
    assert "state-advanced" in html
    assert "state-locked" in html
    assert "state-none" in html


def test_skill_tree_few_easy_setting_can_be_updated(app, client):
    resp = client.post(
        "/skill-tree/few-easy",
        data={"few_easy_topics": ["Hashing", "Sliding Window"]},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    with app.app_context():
        row = get_connection().execute(
            "SELECT value FROM setting WHERE key = 'few_easy_topics'"
        ).fetchone()
        assert row is not None
        assert "Hashing" in row["value"]


def test_badges_page_shows_missing_requirements_and_label(client):
    resp = client.get("/badges")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)

    assert "roughly ready for" in html
    assert "game estimates of readiness" in html.lower()
    assert "JPMorgan Chase" in html
    assert "30 more Medium" in html
    assert "Spark" in html
    assert "Foundation Stone" in html


def test_all_screens_load_offline_without_popups_or_shiny_effects(client):
    routes = ["/", "/log", "/bosses", "/skill-tree", "/badges", "/history", "/import"]
    for route in routes:
        resp = client.get(route)
        assert resp.status_code == 200, f"Route {route} failed"
        html = resp.get_data(as_text=True)
        assert 'src="http' not in html
        assert 'href="http' not in html
        assert "//fonts." not in html
        assert "alert(" not in html
        assert "confetti" not in html.lower()

    css = client.get("/static/style.css").get_data(as_text=True)
    assert "@keyframes" not in css
    assert "animation:" not in css
