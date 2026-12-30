from datetime import date
from pathlib import Path
import sqlite3
from urllib.parse import urlsplit, urlunsplit

from flask import current_app, g

from app import config


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS problem (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    link TEXT NOT NULL UNIQUE,
    difficulty TEXT NOT NULL CHECK (difficulty IN ('Easy', 'Medium', 'Hard')),
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS problem_topic (
    problem_id INTEGER NOT NULL,
    topic TEXT NOT NULL,
    is_main INTEGER NOT NULL DEFAULT 0 CHECK (is_main IN (0, 1)),
    PRIMARY KEY (problem_id, topic),
    FOREIGN KEY (problem_id) REFERENCES problem(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS attempt (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    problem_id INTEGER NOT NULL,
    attempt_type TEXT NOT NULL CHECK (attempt_type IN ('solve', 'import', 'rematch')),
    hint_category TEXT CHECK (
        hint_category IS NULL OR
        hint_category IN ('None', 'Pattern nudge', 'Approach', 'Full solution')
    ),
    time_minutes INTEGER CHECK (time_minutes IS NULL OR time_minutes >= 0),
    outcome TEXT NOT NULL DEFAULT 'solved' CHECK (outcome IN ('solved', 'won', 'failed')),
    attempt_date TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (problem_id) REFERENCES problem(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS rematch (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    problem_id INTEGER NOT NULL UNIQUE,
    stage INTEGER NOT NULL DEFAULT 1,
    due_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'completed')),
    overdue_penalty_applied INTEGER NOT NULL DEFAULT 0 CHECK (overdue_penalty_applied IN (0, 1)),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (problem_id) REFERENCES problem(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS setting (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


def get_connection() -> sqlite3.Connection:
    if "db" not in g:
        db_path = Path(current_app.config["DB_PATH"])
        db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        g.db = conn
    return g.db


def close_connection(exception=None) -> None:
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db(app) -> None:
    db_path = Path(app.config["DB_PATH"])
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    finally:
        conn.close()
    app.teardown_appcontext(close_connection)


def normalize_link(raw_link: str) -> str:
    """Strip query params, fragments, and trailing /description/ from a problem link."""
    link = (raw_link or "").strip()
    if not link:
        return ""
    parts = urlsplit(link)
    scheme = parts.scheme.lower()
    netloc = parts.netloc.lower()
    path = parts.path.rstrip("/")
    if path.lower().endswith("/description"):
        path = path[: -len("/description")]
    if path and not path.startswith("/"):
        path = "/" + path
    normalized_path = f"{path}/" if path else "/"
    if scheme and netloc:
        return urlunsplit((scheme, netloc, normalized_path, "", ""))
    return link.split("?", 1)[0].split("#", 1)[0].rstrip("/") + "/"


def validate_problem_form(form_data: dict, default_date: date) -> tuple[dict | None, list[str]]:
    """Validate log/edit form fields. Returns (cleaned_data, errors)."""
    errors: list[str] = []

    name = (form_data.get("name") or "").strip()
    if not name:
        errors.append("Name is required.")

    raw_link = (form_data.get("link") or "").strip()
    link = normalize_link(raw_link)
    if not raw_link:
        errors.append("Link is required.")

    difficulty = (form_data.get("difficulty") or "").strip()
    if not difficulty:
        errors.append("Difficulty is required.")
    elif difficulty not in config.DIFFICULTIES:
        errors.append(f"Difficulty must be one of: {', '.join(config.DIFFICULTIES)}.")

    main_topic = (form_data.get("main_topic") or "").strip()
    if not main_topic:
        errors.append("Main topic is required.")
    elif main_topic not in config.ALL_TOPICS:
        errors.append(f"Main topic '{main_topic}' is not a valid topic.")

    raw_other_topics = form_data.get("other_topics", [])
    if isinstance(raw_other_topics, str):
        raw_other_topics = [raw_other_topics] if raw_other_topics.strip() else []
    other_topics: list[str] = []
    seen = {main_topic} if main_topic else set()
    for t in raw_other_topics:
        t_clean = (t or "").strip()
        if not t_clean:
            continue
        if t_clean not in config.ALL_TOPICS:
            errors.append(f"Other topic '{t_clean}' is not a valid topic.")
            continue
        if t_clean not in seen:
            seen.add(t_clean)
            other_topics.append(t_clean)

    hint_category = (form_data.get("hint_category") or "").strip()
    if not hint_category:
        errors.append("Hint category is required.")
    elif hint_category not in config.HINT_CATEGORIES:
        errors.append(f"Hint category must be one of: {', '.join(config.HINT_CATEGORIES)}.")

    raw_time = (form_data.get("time_minutes") or "").strip()
    time_minutes: int | None = None
    if raw_time != "":
        try:
            time_minutes = int(raw_time)
            if time_minutes < 0:
                errors.append("Time taken must be 0 or more minutes.")
        except ValueError:
            errors.append("Time taken must be a whole number of minutes.")

    raw_date = (form_data.get("date") or "").strip()
    if not raw_date:
        attempt_date = default_date.isoformat()
    else:
        try:
            parsed = date.fromisoformat(raw_date)
            attempt_date = parsed.isoformat()
        except ValueError:
            errors.append("Date must be a valid YYYY-MM-DD date.")
            attempt_date = raw_date

    notes = (form_data.get("notes") or "").strip()

    if errors:
        return None, errors

    return {
        "name": name,
        "link": link,
        "difficulty": difficulty,
        "main_topic": main_topic,
        "other_topics": other_topics,
        "time_minutes": time_minutes,
        "hint_category": hint_category,
        "notes": notes,
        "attempt_date": attempt_date,
    }, []


def create_problem_log(conn: sqlite3.Connection, cleaned: dict) -> int:
    """Insert a new problem, its topics, and its initial solve attempt."""
    cur = conn.execute(
        """
        INSERT INTO problem (name, link, difficulty, notes)
        VALUES (?, ?, ?, ?)
        """,
        (cleaned["name"], cleaned["link"], cleaned["difficulty"], cleaned["notes"]),
    )
    problem_id = cur.lastrowid

    conn.execute(
        """
        INSERT INTO problem_topic (problem_id, topic, is_main)
        VALUES (?, ?, 1)
        """,
        (problem_id, cleaned["main_topic"]),
    )
    for topic in cleaned["other_topics"]:
        conn.execute(
            """
            INSERT INTO problem_topic (problem_id, topic, is_main)
            VALUES (?, ?, 0)
            """,
            (problem_id, topic),
        )

    conn.execute(
        """
        INSERT INTO attempt (problem_id, attempt_type, hint_category, time_minutes, outcome, attempt_date, notes)
        VALUES (?, 'solve', ?, ?, 'solved', ?, ?)
        """,
        (
            problem_id,
            cleaned["hint_category"],
            cleaned["time_minutes"],
            cleaned["attempt_date"],
            cleaned["notes"],
        ),
    )
    conn.commit()
    return problem_id


def get_problem_detail(conn: sqlite3.Connection, problem_id: int) -> dict | None:
    row = conn.execute(
        """
        SELECT p.id, p.name, p.link, p.difficulty, p.notes,
               a.id AS attempt_id, a.attempt_type, a.hint_category,
               a.time_minutes, a.attempt_date
        FROM problem p
        LEFT JOIN attempt a
          ON a.problem_id = p.id AND a.attempt_type IN ('solve', 'import')
        WHERE p.id = ?
        ORDER BY a.id ASC
        LIMIT 1
        """,
        (problem_id,),
    ).fetchone()
    if row is None:
        return None

    topic_rows = conn.execute(
        "SELECT topic, is_main FROM problem_topic WHERE problem_id = ? ORDER BY is_main DESC, topic ASC",
        (problem_id,),
    ).fetchall()
    main_topic = ""
    other_topics = []
    for tr in topic_rows:
        if tr["is_main"]:
            main_topic = tr["topic"]
        else:
            other_topics.append(tr["topic"])

    return {
        "id": row["id"],
        "name": row["name"],
        "link": row["link"],
        "difficulty": row["difficulty"],
        "notes": row["notes"],
        "attempt_id": row["attempt_id"],
        "attempt_type": row["attempt_type"],
        "hint_category": row["hint_category"],
        "time_minutes": row["time_minutes"],
        "date": row["attempt_date"],
        "main_topic": main_topic,
        "other_topics": other_topics,
    }


def update_problem_log(conn: sqlite3.Connection, problem_id: int, cleaned: dict) -> None:
    """Update a problem, its topics, and its initial solve/import attempt."""
    conn.execute(
        """
        UPDATE problem
        SET name = ?, link = ?, difficulty = ?, notes = ?
        WHERE id = ?
        """,
        (cleaned["name"], cleaned["link"], cleaned["difficulty"], cleaned["notes"], problem_id),
    )

    conn.execute("DELETE FROM problem_topic WHERE problem_id = ?", (problem_id,))
    conn.execute(
        "INSERT INTO problem_topic (problem_id, topic, is_main) VALUES (?, ?, 1)",
        (problem_id, cleaned["main_topic"]),
    )
    for topic in cleaned["other_topics"]:
        conn.execute(
            "INSERT INTO problem_topic (problem_id, topic, is_main) VALUES (?, ?, 0)",
            (problem_id, topic),
        )

    attempt_row = conn.execute(
        """
        SELECT id FROM attempt
        WHERE problem_id = ? AND attempt_type IN ('solve', 'import')
        ORDER BY id ASC
        LIMIT 1
        """,
        (problem_id,),
    ).fetchone()
    if attempt_row is not None:
        conn.execute(
            """
            UPDATE attempt
            SET hint_category = ?, time_minutes = ?, attempt_date = ?, notes = ?
            WHERE id = ?
            """,
            (
                cleaned["hint_category"],
                cleaned["time_minutes"],
                cleaned["attempt_date"],
                cleaned["notes"],
                attempt_row["id"],
            ),
        )
    conn.commit()


def delete_problem_log(conn: sqlite3.Connection, problem_id: int) -> bool:
    cur = conn.execute("DELETE FROM problem WHERE id = ?", (problem_id,))
    conn.commit()
    return cur.rowcount > 0


def query_history(
    conn: sqlite3.Connection,
    search: str = "",
    difficulty: str = "",
    topic: str = "",
    hint: str = "",
) -> list[dict]:
    """Fetch logged problems with optional search and filters."""
    clauses = []
    params: list = []

    if search:
        like = f"%{search.strip()}%"
        clauses.append("(p.name LIKE ? OR p.notes LIKE ? OR p.link LIKE ?)")
        params.extend([like, like, like])

    if difficulty:
        clauses.append("p.difficulty = ?")
        params.append(difficulty)

    if hint:
        clauses.append("a.hint_category = ?")
        params.append(hint)

    if topic:
        clauses.append(
            "EXISTS (SELECT 1 FROM problem_topic pt WHERE pt.problem_id = p.id AND pt.topic = ?)"
        )
        params.append(topic)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    rows = conn.execute(
        f"""
        SELECT p.id, p.name, p.link, p.difficulty, p.notes,
               a.attempt_type, a.hint_category, a.time_minutes, a.attempt_date
        FROM problem p
        LEFT JOIN attempt a
          ON a.id = (
              SELECT a2.id FROM attempt a2
              WHERE a2.problem_id = p.id AND a2.attempt_type IN ('solve', 'import')
              ORDER BY a2.id ASC
              LIMIT 1
          )
        {where_sql}
        ORDER BY a.attempt_date DESC, p.id DESC
        """,
        params,
    ).fetchall()

    if not rows:
        return []

    ids = [r["id"] for r in rows]
    placeholders = ",".join("?" for _ in ids)
    topic_rows = conn.execute(
        f"""
        SELECT problem_id, topic, is_main
        FROM problem_topic
        WHERE problem_id IN ({placeholders})
        ORDER BY is_main DESC, topic ASC
        """,
        ids,
    ).fetchall()

    topics_by_problem: dict[int, dict] = {pid: {"main": "", "other": []} for pid in ids}
    for tr in topic_rows:
        entry = topics_by_problem[tr["problem_id"]]
        if tr["is_main"]:
            entry["main"] = tr["topic"]
        else:
            entry["other"].append(tr["topic"])

    results = []
    for r in rows:
        t = topics_by_problem[r["id"]]
        results.append(
            {
                "id": r["id"],
                "name": r["name"],
                "link": r["link"],
                "difficulty": r["difficulty"],
                "notes": r["notes"],
                "attempt_type": r["attempt_type"],
                "hint_category": r["hint_category"],
                "time_minutes": r["time_minutes"],
                "date": r["attempt_date"],
                "main_topic": t["main"],
                "other_topics": t["other"],
            }
        )
    return results
