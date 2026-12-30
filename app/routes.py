from datetime import timedelta
import json
import sqlite3
from flask import Blueprint, Response, abort, current_app, redirect, render_template, request, url_for

from app import config
from app.db import (
    create_problem_log,
    delete_problem_log,
    get_connection,
    get_problem_detail,
    query_history,
    update_problem_log,
    validate_problem_form,
)
from app.engine import replay_state, sync_rematch_table
from app.io_utils import (
    _get_existing_links,
    commit_import,
    export_backup_json,
    export_logs_csv,
    parse_import_csv,
    restore_backup_json,
)


bp = Blueprint("main", __name__)


def _today_str() -> str:
    return current_app.extensions["clock"].today().isoformat()


@bp.context_processor
def inject_common():
    return {"today": _today_str()}


def _form_dict_from_request() -> dict:
    return {
        "name": request.form.get("name", ""),
        "link": request.form.get("link", ""),
        "difficulty": request.form.get("difficulty", ""),
        "main_topic": request.form.get("main_topic", ""),
        "other_topics": request.form.getlist("other_topics"),
        "time_minutes": request.form.get("time_minutes", ""),
        "hint_category": request.form.get("hint_category", ""),
        "notes": request.form.get("notes", ""),
        "date": request.form.get("date", ""),
    }


def _render_log_form(mode: str, values: dict, errors: list[str] | None = None, problem_id: int | None = None, status: int = 200):
    return (
        render_template(
            "log_form.html",
            mode=mode,
            values=values,
            errors=errors or [],
            problem_id=problem_id,
            difficulties=config.DIFFICULTIES,
            hint_categories=config.HINT_CATEGORIES,
            skill_tree_levels=config.SKILL_TREE_LEVELS,
        ),
        status,
    )


def _build_heatmap_days(today, heatmap_xp_by_day: dict[str, int], num_days: int = 84) -> list[dict]:
    """Build the last num_days (default 12 weeks) ending on today for the activity heatmap."""
    start = today - timedelta(days=num_days - 1)
    days = []
    for i in range(num_days):
        d = start + timedelta(days=i)
        iso = d.isoformat()
        xp = heatmap_xp_by_day.get(iso, 0)
        if xp <= 0:
            level = 0
        elif xp < 50:
            level = 1
        elif xp < 100:
            level = 2
        elif xp < 140:
            level = 3
        else:
            level = 4
        days.append({"date": iso, "xp": xp, "level": level, "is_today": d == today})
    return days


@bp.route("/")
def index():
    conn = get_connection()
    today = current_app.extensions["clock"].today()
    state = replay_state(conn, today)
    heatmap_days = _build_heatmap_days(today, state["heatmap_xp_by_day"], num_days=84)
    return render_template(
        "index.html",
        state=state,
        heatmap_days=heatmap_days,
    )


@bp.route("/skill-tree")
def skill_tree():
    conn = get_connection()
    today = current_app.extensions["clock"].today()
    state = replay_state(conn, today)
    message = request.args.get("msg", "")
    return render_template(
        "skill_tree.html",
        levels=config.SKILL_TREE_LEVELS,
        topics=state["topics"],
        unlocked_levels=state["unlocked_levels"],
        level_unlock_details=state["level_unlock_details"],
        few_easy_topics=state["few_easy_topics"],
        all_topics=config.ALL_TOPICS,
        message=message,
    )


@bp.route("/skill-tree/few-easy", methods=["POST"])
def update_few_easy_topics():
    conn = get_connection()
    selected = [t for t in request.form.getlist("few_easy_topics") if t in config.ALL_TOPICS]
    conn.execute(
        "INSERT OR REPLACE INTO setting (key, value) VALUES ('few_easy_topics', ?)",
        (json.dumps(selected),),
    )
    conn.commit()
    return redirect(url_for("main.skill_tree", msg="Updated few-Easy topics list."))


@bp.route("/badges")
def badges():
    conn = get_connection()
    today = current_app.extensions["clock"].today()
    state = replay_state(conn, today)
    return render_template(
        "badges.html",
        company_badges=state["company_badges"],
        streak_badges=state["streak_badges"],
        tree_badges=state["tree_badges"],
        best_streak=state["best_streak"],
    )


@bp.route("/log", methods=["GET", "POST"])
def log_problem():
    today = current_app.extensions["clock"].today()

    if request.method == "GET":
        defaults = {
            "name": "",
            "link": "",
            "difficulty": "",
            "main_topic": "",
            "other_topics": [],
            "time_minutes": "",
            "hint_category": "",
            "notes": "",
            "date": today.isoformat(),
        }
        return _render_log_form("create", defaults)

    raw = _form_dict_from_request()
    cleaned, errors = validate_problem_form(raw, default_date=today)
    if errors:
        return _render_log_form("create", raw, errors=errors, status=400)

    conn = get_connection()
    try:
        create_problem_log(conn, cleaned)
    except sqlite3.IntegrityError:
        return _render_log_form(
            "create",
            raw,
            errors=["This problem link has already been logged (duplicate link)."],
            status=400,
        )

    return redirect(url_for("main.history"))


@bp.route("/history")
def history():
    conn = get_connection()
    today = current_app.extensions["clock"].today()
    state = replay_state(conn, today)

    search = request.args.get("q", "").strip()
    difficulty = request.args.get("difficulty", "").strip()
    topic = request.args.get("topic", "").strip()
    hint = request.args.get("hint", "").strip()

    rows = query_history(
        conn,
        search=search,
        difficulty=difficulty,
        topic=topic,
        hint=hint,
    )
    for row in rows:
        p_state = state["problems"].get(row["id"])
        row["xp"] = p_state["initial_xp"] if p_state else 0

    return render_template(
        "history.html",
        rows=rows,
        total_xp=state["total_xp"],
        search=search,
        difficulty=difficulty,
        topic=topic,
        hint=hint,
        difficulties=config.DIFFICULTIES,
        hint_categories=config.HINT_CATEGORIES,
        all_topics=config.ALL_TOPICS,
    )


@bp.route("/problems/<int:problem_id>/edit", methods=["GET", "POST"])
def edit_problem(problem_id: int):
    conn = get_connection()
    existing = get_problem_detail(conn, problem_id)
    if existing is None:
        abort(404)

    today = current_app.extensions["clock"].today()

    if request.method == "GET":
        values = {
            "name": existing["name"],
            "link": existing["link"],
            "difficulty": existing["difficulty"],
            "main_topic": existing["main_topic"],
            "other_topics": existing["other_topics"],
            "time_minutes": "" if existing["time_minutes"] is None else str(existing["time_minutes"]),
            "hint_category": existing["hint_category"] or "",
            "notes": existing["notes"],
            "date": existing["date"] or today.isoformat(),
        }
        return _render_log_form("edit", values, problem_id=problem_id)

    raw = _form_dict_from_request()
    cleaned, errors = validate_problem_form(raw, default_date=today)
    if errors:
        return _render_log_form("edit", raw, errors=errors, problem_id=problem_id, status=400)

    try:
        update_problem_log(conn, problem_id, cleaned)
    except sqlite3.IntegrityError:
        return _render_log_form(
            "edit",
            raw,
            errors=["Another log already uses this problem link (duplicate link)."],
            problem_id=problem_id,
            status=400,
        )

    return redirect(url_for("main.history"))


@bp.route("/problems/<int:problem_id>/delete", methods=["POST"])
def delete_problem(problem_id: int):
    conn = get_connection()
    delete_problem_log(conn, problem_id)
    return redirect(url_for("main.history"))


@bp.route("/bosses")
def bosses():
    conn = get_connection()
    today = current_app.extensions["clock"].today()
    state = sync_rematch_table(conn, today)
    message = request.args.get("msg", "")
    error_message = request.args.get("err", "")
    return render_template(
        "bosses.html",
        due_bosses=state["due_bosses"],
        upcoming_bosses=state["upcoming_bosses"],
        completed_count=len(state["completed_bosses"]),
        total_xp=state["total_xp"],
        message=message,
        error_message=error_message,
    )


@bp.route("/rematches/<int:problem_id>", methods=["POST"])
def submit_rematch(problem_id: int):
    conn = get_connection()
    today = current_app.extensions["clock"].today()
    state = replay_state(conn, today)

    target = next((b for b in state["bosses"] if b["problem_id"] == problem_id), None)
    if target is None:
        abort(404)

    if not target["is_due"]:
        return (
            render_template(
                "bosses.html",
                due_bosses=state["due_bosses"],
                upcoming_bosses=state["upcoming_bosses"],
                completed_count=len(state["completed_bosses"]),
                total_xp=state["total_xp"],
                message="",
                error_message=f"This boss rematch is not due until {target['due_date']}.",
            ),
            400,
        )

    action = (request.form.get("action") or "").strip().lower()
    hint_category = (request.form.get("hint_category") or "").strip()

    if action == "failed":
        outcome = "failed"
        stored_hint = None
        msg = f"Marked {target['name']} as failed. Returns in {config.REMATCH_FAIL_RETRY_DAYS} days."
    elif hint_category in config.WIN_HINT_CATEGORIES:
        outcome = "won"
        stored_hint = hint_category
        xp_gain = config.REMATCH_WIN_XP[target["difficulty"]]
        msg = f"Won rematch for {target['name']} (+{xp_gain} XP, hint: {hint_category})."
    elif hint_category in ("Approach", "Full solution"):
        outcome = "failed"
        stored_hint = hint_category
        msg = f"Failed rematch for {target['name']} ({hint_category}). Returns in {config.REMATCH_FAIL_RETRY_DAYS} days."
    else:
        return (
            render_template(
                "bosses.html",
                due_bosses=state["due_bosses"],
                upcoming_bosses=state["upcoming_bosses"],
                completed_count=len(state["completed_bosses"]),
                total_xp=state["total_xp"],
                message="",
                error_message="Choose a valid rematch outcome.",
            ),
            400,
        )

    conn.execute(
        """
        INSERT INTO attempt (problem_id, attempt_type, hint_category, time_minutes, outcome, attempt_date, notes)
        VALUES (?, 'rematch', ?, NULL, ?, ?, '')
        """,
        (problem_id, stored_hint, outcome, today.isoformat()),
    )
    conn.commit()
    sync_rematch_table(conn, today)

    return redirect(url_for("main.bosses", msg=msg))


@bp.route("/import", methods=["GET", "POST"])
def import_csv():
    conn = get_connection()
    today = current_app.extensions["clock"].today()
    message = request.args.get("msg", "")
    error_message = ""

    if request.method == "GET":
        return render_template(
            "import.html",
            preview=None,
            csv_text="",
            message=message,
            error_message=error_message,
        )

    action = request.form.get("action", "preview")
    csv_text = request.form.get("csv_text", "")
    uploaded = request.files.get("csv_file")
    if uploaded and uploaded.filename:
        try:
            csv_text = uploaded.read().decode("utf-8-sig")
        except UnicodeDecodeError:
            return (
                render_template(
                    "import.html",
                    preview=None,
                    csv_text="",
                    message="",
                    error_message="Could not decode CSV file as UTF-8.",
                ),
                400,
            )

    if not csv_text.strip():
        return (
            render_template(
                "import.html",
                preview=None,
                csv_text="",
                message="",
                error_message="Please select a CSV file to preview.",
            ),
            400,
        )

    existing_links = _get_existing_links(conn)
    parsed = parse_import_csv(csv_text, existing_links=existing_links)

    if action == "confirm":
        if parsed["error_count"] > 0:
            return (
                render_template(
                    "import.html",
                    preview=parsed,
                    csv_text=csv_text,
                    message="",
                    error_message="Import cancelled: fix the flagged error(s) first. Nothing was saved.",
                ),
                400,
            )
        added = commit_import(conn, parsed, today)
        return redirect(
            url_for(
                "main.import_csv",
                msg=f"Imported {added} new problem(s) ({parsed['duplicate_count']} duplicate(s) skipped).",
            )
        )

    return render_template(
        "import.html",
        preview=parsed,
        csv_text=csv_text,
        message="",
        error_message="",
    )


@bp.route("/export/backup.json")
def download_backup():
    conn = get_connection()
    data = export_backup_json(conn)
    return Response(
        data,
        mimetype="application/json",
        headers={"Content-Disposition": 'attachment; filename="dsa_quest_backup.json"'},
    )


@bp.route("/export/logs.csv")
def download_logs_csv():
    conn = get_connection()
    data = export_logs_csv(conn)
    return Response(
        data,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="dsa_quest_logs.csv"'},
    )


@bp.route("/restore", methods=["POST"])
def restore_backup():
    conn = get_connection()
    uploaded = request.files.get("backup_file")
    if not uploaded or not uploaded.filename:
        return (
            render_template(
                "import.html",
                preview=None,
                csv_text="",
                message="",
                error_message="Please select a JSON backup file to restore.",
            ),
            400,
        )
    try:
        json_text = uploaded.read().decode("utf-8-sig")
        counts = restore_backup_json(conn, json_text)
    except (UnicodeDecodeError, ValueError) as exc:
        return (
            render_template(
                "import.html",
                preview=None,
                csv_text="",
                message="",
                error_message=str(exc),
            ),
            400,
        )
    return redirect(
        url_for(
            "main.import_csv",
            msg=f"Backup restored: {counts['problem']} problem(s) and {counts['attempt']} attempt(s).",
        )
    )
