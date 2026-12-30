from datetime import date, timedelta
from pathlib import Path
import subprocess

from app import create_app
from app.clock import FixedClock, SystemClock
from app import config


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_start_page_loads_offline(client):
    """The Flask start page returns HTTP 200 with no external asset URLs."""
    response = client.get("/")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "DSA Quest" in html
    assert "http://" not in html
    assert "https://" not in html
    assert "//fonts." not in html


def test_static_css_is_local_and_served(client):
    """Local stylesheet loads with HTTP 200."""
    response = client.get("/static/style.css")
    assert response.status_code == 200


def test_fixed_clock_day_30():
    """Setting the test clock to Day 30 makes the app treat Day 30 as today."""
    day_0 = date(2026, 1, 1)
    day_30 = day_0 + timedelta(days=30)
    clock = FixedClock(day_30)
    app = create_app(clock=clock, config_overrides={"TESTING": True})

    assert app.extensions["clock"].today() == day_30

    client = app.test_client()
    response = client.get("/")
    assert response.status_code == 200
    assert day_30.isoformat() in response.get_data(as_text=True)


def test_fixed_clock_can_advance_to_day_30():
    """FixedClock can be set or advanced to another date after app creation."""
    day_0 = date(2026, 1, 1)
    day_30 = day_0 + timedelta(days=30)
    clock = FixedClock(day_0)
    app = create_app(clock=clock, config_overrides={"TESTING": True})
    client = app.test_client()

    assert day_0.isoformat() in client.get("/").get_data(as_text=True)

    clock.set_date(day_30)
    assert app.extensions["clock"].today() == day_30
    assert day_30.isoformat() in client.get("/").get_data(as_text=True)


def test_system_clock_returns_real_today():
    clock = SystemClock()
    assert clock.today() == date.today()


def test_config_contains_core_spec_values():
    """All core starting numbers from the build spec live in one config file."""
    assert config.XP_TABLE["None"] == {"Easy": 30, "Medium": 70, "Hard": 130}
    assert config.XP_TABLE["Pattern nudge"] == {"Easy": 20, "Medium": 45, "Hard": 80}
    assert config.XP_TABLE["Approach"] == {"Easy": 10, "Medium": 22, "Hard": 40}
    assert config.XP_TABLE["Full solution"] == {"Easy": 0, "Medium": 5, "Hard": 10}
    assert config.HARD_SPEED_BONUS_XP == 20
    assert config.HARD_SPEED_BONUS_MAX_MINUTES == 45
    assert config.DAILY_GOAL_XP == 140
    assert config.INITIAL_FREEZES == 1
    assert config.MAX_FREEZES == 3
    assert config.IDLE_DAYS_BEFORE_PENALTY == 7
    assert config.IDLE_PENALTY_XP_PER_DAY == 60
    assert len(config.SKILL_TREE_LEVELS) == 7
    total_topics = sum(len(lvl["topics"]) for lvl in config.SKILL_TREE_LEVELS)
    assert total_topics == 44


def test_run_bat_exists():
    run_bat = PROJECT_ROOT / "run.bat"
    assert run_bat.is_file()
    content = run_bat.read_text(encoding="utf-8")
    assert "app.py" in content


def test_git_ignores_database_and_csv(tmp_path):
    """Creating a database and a CSV in the project root leaves neither in git status."""
    db_file = PROJECT_ROOT / "_step0_ignore_check.db"
    csv_file = PROJECT_ROOT / "_step0_ignore_check.csv"
    try:
        db_file.write_text("dummy", encoding="utf-8")
        csv_file.write_text("a,b\n1,2\n", encoding="utf-8")

        result = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        status_output = result.stdout
        assert "_step0_ignore_check.db" not in status_output
        assert "_step0_ignore_check.csv" not in status_output
    finally:
        if db_file.exists():
            db_file.unlink()
        if csv_file.exists():
            csv_file.unlink()
