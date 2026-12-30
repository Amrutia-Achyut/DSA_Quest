import csv
from datetime import date
import io
import json
import sqlite3

from app import config
from app.db import normalize_link


BACKUP_TABLES = ("problem", "problem_topic", "attempt", "rematch", "setting")
REQUIRED_CSV_COLUMNS = ("name", "difficulty", "revision rate", "link", "notes", "topic")

_TOPIC_CANONICAL_LOWER = {t.lower(): t for t in config.ALL_TOPICS}
_DIFFICULTY_CANONICAL_LOWER = {d.lower(): d for d in config.DIFFICULTIES}


def _normalize_topic_name(raw_topic: str) -> str | None:
    key = raw_topic.strip().lower()
    if not key:
        return None
    if key in config.CSV_TOPIC_ALIASES:
        return config.CSV_TOPIC_ALIASES[key]
    if key in _TOPIC_CANONICAL_LOWER:
        return _TOPIC_CANONICAL_LOWER[key]
    return None


def _get_existing_links(conn: sqlite3.Connection) -> set[str]:
    return {r["link"] for r in conn.execute("SELECT link FROM problem").fetchall()}


def parse_import_csv(csv_text: str, existing_links: set[str] | None = None) -> dict:
    """Parse a 'DSA Sheet - Leetcode' CSV and return a preview structure with errors flagged."""
    existing = set(existing_links or set())
    seen_in_file: set[str] = set()

    reader = csv.reader(io.StringIO(csv_text.lstrip("\ufeff")))
    all_rows = list(reader)

    header_idx = None
    sr_col = None
    col_map: dict[str, int] = {}

    for idx, row in enumerate(all_rows):
        for col_idx, cell in enumerate(row):
            if cell.strip().lower() == config.CSV_HEADER_MARKER.lower():
                header_idx = idx
                sr_col = col_idx
                for h_idx in range(col_idx, len(row)):
                    header_name = row[h_idx].strip().lower()
                    if header_name:
                        col_map[header_name] = h_idx
                break
        if header_idx is not None:
            break

    if header_idx is None:
        return {
            "has_header": False,
            "rows": [],
            "valid_new_count": 0,
            "duplicate_count": 0,
            "error_count": 1,
            "global_errors": [f"Could not find header row starting with '{config.CSV_HEADER_MARKER}'."],
        }

    missing_cols = [c for c in REQUIRED_CSV_COLUMNS if c not in col_map]
    if missing_cols:
        return {
            "has_header": True,
            "rows": [],
            "valid_new_count": 0,
            "duplicate_count": 0,
            "error_count": 1,
            "global_errors": [f"Missing required CSV column(s): {', '.join(missing_cols)}."],
        }

    def cell_at(row: list[str], key: str) -> str:
        c = col_map[key]
        return row[c].strip() if c < len(row) else ""

    parsed_rows = []
    valid_new_count = 0
    duplicate_count = 0
    error_count = 0

    for row_num, row in enumerate(all_rows[header_idx + 1 :], start=header_idx + 2):
        name = cell_at(row, "name")
        difficulty_raw = cell_at(row, "difficulty")
        revision_raw = cell_at(row, "revision rate")
        link_raw = cell_at(row, "link")
        notes = cell_at(row, "notes")
        topic_raw = cell_at(row, "topic")

        # Ignore empty rows (including numbered blank rows like 41..50)
        if not any((name, difficulty_raw, revision_raw, link_raw, notes, topic_raw)):
            continue

        row_errors = []

        if not name:
            row_errors.append("Name is empty.")

        difficulty = _DIFFICULTY_CANONICAL_LOWER.get(difficulty_raw.lower(), "")
        if not difficulty:
            row_errors.append(f"Unknown difficulty: '{difficulty_raw}'.")

        hint_category = config.CSV_REVISION_RATE_TO_HINT.get(revision_raw.lower(), "")
        if not hint_category:
            row_errors.append(f"Unknown Revision Rate: '{revision_raw}'.")

        link = normalize_link(link_raw)
        if not link:
            row_errors.append("Link is empty.")

        topics: list[str] = []
        if not topic_raw:
            row_errors.append("Topic is empty.")
        else:
            for part in topic_raw.split(","):
                part_clean = part.strip()
                if not part_clean:
                    continue
                canonical = _normalize_topic_name(part_clean)
                if canonical is None:
                    row_errors.append(f"Unknown topic: '{part_clean}'.")
                elif canonical not in topics:
                    topics.append(canonical)
            if not topics and not row_errors:
                row_errors.append("Topic is empty.")

        main_topic = topics[0] if topics else ""
        other_topics = topics[1:] if len(topics) > 1 else []

        is_duplicate = False
        if link and not row_errors:
            if link in existing or link in seen_in_file:
                is_duplicate = True
            else:
                seen_in_file.add(link)

        if row_errors:
            status = "error"
            error_count += 1
        elif is_duplicate:
            status = "duplicate"
            duplicate_count += 1
        else:
            status = "ready"
            valid_new_count += 1

        parsed_rows.append(
            {
                "row_num": row_num,
                "name": name,
                "difficulty": difficulty or difficulty_raw,
                "revision_rate": revision_raw,
                "hint_category": hint_category,
                "link": link or link_raw,
                "notes": notes,
                "main_topic": main_topic,
                "other_topics": other_topics,
                "topics_display": ", ".join(topics) if topics else topic_raw,
                "status": status,
                "errors": row_errors,
            }
        )

    return {
        "has_header": True,
        "rows": parsed_rows,
        "valid_new_count": valid_new_count,
        "duplicate_count": duplicate_count,
        "error_count": error_count,
        "global_errors": [],
    }


def commit_import(conn: sqlite3.Connection, parsed: dict, import_date: date) -> int:
    """Commit parsed CSV rows atomically. Refuses if any error exists."""
    if parsed["error_count"] > 0:
        raise ValueError("Cannot import CSV while validation errors exist.")

    added = 0
    iso_date = import_date.isoformat()

    for row in parsed["rows"]:
        if row["status"] != "ready":
            continue
        cur = conn.execute(
            """
            INSERT INTO problem (name, link, difficulty, notes)
            VALUES (?, ?, ?, ?)
            """,
            (row["name"], row["link"], row["difficulty"], row["notes"]),
        )
        problem_id = cur.lastrowid

        conn.execute(
            "INSERT INTO problem_topic (problem_id, topic, is_main) VALUES (?, ?, 1)",
            (problem_id, row["main_topic"]),
        )
        for other in row["other_topics"]:
            conn.execute(
                "INSERT INTO problem_topic (problem_id, topic, is_main) VALUES (?, ?, 0)",
                (problem_id, other),
            )

        conn.execute(
            """
            INSERT INTO attempt (problem_id, attempt_type, hint_category, time_minutes, outcome, attempt_date, notes)
            VALUES (?, 'import', ?, NULL, 'solved', ?, ?)
            """,
            (problem_id, row["hint_category"], iso_date, row["notes"]),
        )
        added += 1

    conn.commit()
    return added


def export_backup_json(conn: sqlite3.Connection) -> str:
    """Export all tables as a restorable JSON string."""
    tables = {}
    for table in BACKUP_TABLES:
        rows = conn.execute(f"SELECT * FROM {table}").fetchall()
        tables[table] = [dict(r) for r in rows]

    payload = {
        "version": 1,
        "tables": tables,
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def restore_backup_json(conn: sqlite3.Connection, json_text: str) -> dict[str, int]:
    """Validate and atomically restore all tables from a JSON backup."""
    try:
        payload = json.loads(json_text)
    except (ValueError, TypeError) as exc:
        raise ValueError(f"Invalid JSON backup file: {exc}") from exc

    if not isinstance(payload, dict) or not isinstance(payload.get("tables"), dict):
        raise ValueError("Invalid backup structure: missing 'tables' object.")

    tables_data = payload["tables"]
    missing = [t for t in BACKUP_TABLES if t not in tables_data or not isinstance(tables_data[t], list)]
    if missing:
        raise ValueError(f"Invalid backup structure: missing table(s) {', '.join(missing)}.")

    restored_counts: dict[str, int] = {}
    try:
        conn.execute("BEGIN")
        for table in ("rematch", "attempt", "problem_topic", "problem", "setting"):
            conn.execute(f"DELETE FROM {table}")

        for table in BACKUP_TABLES:
            rows = tables_data[table]
            for row in rows:
                if not isinstance(row, dict) or not row:
                    continue
                cols = list(row.keys())
                col_sql = ", ".join(cols)
                placeholders = ", ".join("?" for _ in cols)
                values = [row[c] for c in cols]
                conn.execute(
                    f"INSERT INTO {table} ({col_sql}) VALUES ({placeholders})",
                    values,
                )
            restored_counts[table] = len(rows)
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    return restored_counts


def export_logs_csv(conn: sqlite3.Connection) -> str:
    """Export one row per logged problem as properly escaped CSV."""
    rows = conn.execute(
        """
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
        ORDER BY a.attempt_date ASC, p.id ASC
        """
    ).fetchall()

    topics_map: dict[int, tuple[str, list[str]]] = {}
    if rows:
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
        temp: dict[int, dict] = {pid: {"main": "", "other": []} for pid in ids}
        for tr in topic_rows:
            if tr["is_main"]:
                temp[tr["problem_id"]]["main"] = tr["topic"]
            else:
                temp[tr["problem_id"]]["other"].append(tr["topic"])
        for pid, d in temp.items():
            topics_map[pid] = (d["main"], d["other"])

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(
        [
            "Name",
            "Link",
            "Difficulty",
            "Main Topic",
            "Other Topics",
            "Time Minutes",
            "Hint Category",
            "Date",
            "Attempt Type",
            "Notes",
        ]
    )
    for r in rows:
        main_topic, other_topics = topics_map.get(r["id"], ("", []))
        writer.writerow(
            [
                r["name"],
                r["link"],
                r["difficulty"],
                main_topic,
                ", ".join(other_topics),
                "" if r["time_minutes"] is None else r["time_minutes"],
                r["hint_category"] or "",
                r["attempt_date"] or "",
                r["attempt_type"] or "",
                r["notes"],
            ]
        )
    return buf.getvalue()
