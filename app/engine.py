from datetime import date, timedelta
import json
import sqlite3

from app import config


HINT_RANK = {
    "None": 0,
    "Pattern nudge": 1,
    "Approach": 2,
    "Full solution": 3,
}


def calculate_attempt_xp(
    difficulty: str,
    hint_category: str,
    time_minutes: int | None,
    attempt_type: str = "solve",
) -> int:
    """Compute XP for a solve or import attempt, floored at MIN_SOLVE_XP."""
    base = config.XP_TABLE[hint_category][difficulty]
    bonus = 0
    if (
        attempt_type == "solve"
        and difficulty == "Hard"
        and hint_category == "None"
        and time_minutes is not None
        and time_minutes <= config.HARD_SPEED_BONUS_MAX_MINUTES
    ):
        bonus = config.HARD_SPEED_BONUS_XP
    return max(config.MIN_SOLVE_XP, base + bonus)


def is_boss_solve(
    difficulty: str,
    hint_category: str,
    time_minutes: int | None,
    attempt_type: str = "solve",
) -> bool:
    """Return True if a solve/import becomes a boss (any hint or slow solve)."""
    if hint_category != "None":
        return True
    if attempt_type == "solve" and time_minutes is not None:
        return time_minutes > config.SLOW_THRESHOLDS_MINUTES[difficulty]
    return False


def get_few_easy_topics(conn: sqlite3.Connection) -> set[str]:
    """Return the editable few-Easy topics set from settings or config default."""
    row = conn.execute(
        "SELECT value FROM setting WHERE key = 'few_easy_topics'"
    ).fetchone()
    if row is not None:
        try:
            parsed = json.loads(row["value"])
            if isinstance(parsed, list):
                return {str(t) for t in parsed}
        except (ValueError, TypeError):
            pass
    return set(config.FEW_EASY_TOPICS)


def _evaluate_topic_level(counts: dict, is_few_easy: bool) -> str:
    has_basic = counts["easy_qualifying"] >= config.TOPIC_BASIC_EASY_COUNT or (
        is_few_easy and counts["medium_qualifying"] >= config.TOPIC_FEW_EASY_BASIC_MEDIUM_COUNT
    )
    if not has_basic:
        return "None"

    has_intermediate = (
        counts["medium_no_hint"] >= config.TOPIC_INTERMEDIATE_NO_HINT_MEDIUM_COUNT
        or counts["medium_qualifying"] >= config.TOPIC_INTERMEDIATE_MAX_NUDGE_MEDIUM_COUNT
    )
    if not has_intermediate:
        return "Basic"

    has_advanced = counts["hard_qualifying"] >= config.TOPIC_ADVANCED_HARD_COUNT
    if has_advanced:
        return "Advanced"
    return "Intermediate"


def evaluate_rank(
    xp: int,
    medium: int,
    hard: int,
    basic: int,
    intermediate: int,
    advanced: int,
) -> dict:
    """Return the highest rank dict whose requirements are all met."""
    current = config.RANKS[0]
    for req in config.RANKS:
        if (
            xp >= req["xp"]
            and medium >= req["medium"]
            and hard >= req["hard"]
            and basic >= req["basic"]
            and intermediate >= req["intermediate"]
            and advanced >= req["advanced"]
        ):
            current = req
    return current


def _is_at_least(level: str, target: str) -> bool:
    order = {"None": 0, "Basic": 1, "Intermediate": 2, "Advanced": 3}
    return order.get(level, 0) >= order.get(target, 0)


def _compute_rank_and_badges(
    total_xp: int,
    problems: dict[int, dict],
    topics: dict[str, dict],
    best_streak: int,
) -> dict:
    # Medium and Hard counts exclude full-solution effective hints
    medium_count = sum(
        1
        for p in problems.values()
        if p["difficulty"] == "Medium"
        and p["effective_hint"] is not None
        and p["effective_hint"] != "Full solution"
    )
    hard_count = sum(
        1
        for p in problems.values()
        if p["difficulty"] == "Hard"
        and p["effective_hint"] is not None
        and p["effective_hint"] != "Full solution"
    )
    basic_count = sum(1 for t in topics.values() if _is_at_least(t["level"], "Basic"))
    intermediate_count = sum(1 for t in topics.values() if _is_at_least(t["level"], "Intermediate"))
    advanced_count = sum(1 for t in topics.values() if _is_at_least(t["level"], "Advanced"))
    advanced_dp_count = sum(
        1
        for name in config.DP_TOPICS
        if _is_at_least(topics[name]["level"], "Advanced")
    )

    rank_counts = {
        "xp": total_xp,
        "medium": medium_count,
        "hard": hard_count,
        "basic": basic_count,
        "intermediate": intermediate_count,
        "advanced": advanced_count,
        "advanced_dp": advanced_dp_count,
    }

    current_rank = evaluate_rank(
        total_xp, medium_count, hard_count, basic_count, intermediate_count, advanced_count
    )
    current_idx = next(i for i, r in enumerate(config.RANKS) if r["rank"] == current_rank["rank"])
    next_rank = config.RANKS[current_idx + 1] if current_idx + 1 < len(config.RANKS) else None

    rank_progress = []
    if next_rank is not None:
        fields = (
            ("XP", total_xp, next_rank["xp"]),
            ("Medium", medium_count, next_rank["medium"]),
            ("Hard", hard_count, next_rank["hard"]),
            ("Basic topics", basic_count, next_rank["basic"]),
            ("Intermediate topics", intermediate_count, next_rank["intermediate"]),
            ("Advanced topics", advanced_count, next_rank["advanced"]),
        )
        for label, cur_val, needed in fields:
            rank_progress.append(
                {
                    "label": label,
                    "current": cur_val,
                    "needed": needed,
                    "met": cur_val >= needed,
                }
            )

    # Level unlocks (Level 1 is always unlocked)
    level_topics_map = {
        lvl["level"]: [t["name"] for t in lvl["topics"]]
        for lvl in config.SKILL_TREE_LEVELS
    }
    unlocked_levels: dict[int, bool] = {1: True}
    level_unlock_details: dict[int, dict] = {1: {"unlocked": True, "missing": []}}
    for lvl_num, rule in sorted(config.LEVEL_UNLOCK_RULES.items()):
        prev_basic = sum(
            1 for tn in level_topics_map[rule["prev_level"]] if _is_at_least(topics[tn]["level"], "Basic")
        )
        missing = []
        if prev_basic < rule["basic_needed"]:
            missing.append(f"{rule['basic_needed'] - prev_basic} more Level {rule['prev_level']} topic(s) at Basic")
        if medium_count < rule["medium"]:
            missing.append(f"{rule['medium'] - medium_count} more Medium")
        if hard_count < rule["hard"]:
            missing.append(f"{rule['hard'] - hard_count} more Hard")
        is_unlocked = len(missing) == 0
        unlocked_levels[lvl_num] = is_unlocked
        level_unlock_details[lvl_num] = {
            "unlocked": is_unlocked,
            "prev_level": rule["prev_level"],
            "basic_current": prev_basic,
            "basic_needed": rule["basic_needed"],
            "medium_current": medium_count,
            "medium_needed": rule["medium"],
            "hard_current": hard_count,
            "hard_needed": rule["hard"],
            "missing": missing,
        }

    # Company badges (cumulative topics and counts)
    company_badges = []
    cumulative_topics: list[str] = []
    for badge in config.COMPANY_BADGES:
        for tn in badge["topics_intermediate"]:
            if tn not in cumulative_topics:
                cumulative_topics.append(tn)

        missing = []
        missing_topics = [tn for tn in cumulative_topics if not _is_at_least(topics[tn]["level"], "Intermediate")]
        if missing_topics:
            missing.append(f"Intermediate needed: {', '.join(missing_topics)}")
        if medium_count < badge["medium"]:
            missing.append(f"{badge['medium'] - medium_count} more Medium ({medium_count}/{badge['medium']})")
        if hard_count < badge["hard"]:
            missing.append(f"{badge['hard'] - hard_count} more Hard ({hard_count}/{badge['hard']})")

        adv_needed = badge.get("advanced_topics_needed", 0)
        if adv_needed and advanced_count < adv_needed:
            missing.append(f"{adv_needed - advanced_count} more Advanced topic(s) ({advanced_count}/{adv_needed})")
        adv_dp_needed = badge.get("advanced_dp_needed", 0)
        if adv_dp_needed and advanced_dp_count < adv_dp_needed:
            missing.append(f"{adv_dp_needed - advanced_dp_count} more Advanced DP topic(s) ({advanced_dp_count}/{adv_dp_needed})")

        company_badges.append(
            {
                "name": badge["name"],
                "label": f"roughly ready for {badge['name']} (SDE-1)",
                "earned": len(missing) == 0,
                "missing": missing,
                "required_topics": list(cumulative_topics),
                "medium_needed": badge["medium"],
                "hard_needed": badge["hard"],
            }
        )

    # Streak badges (based on best_streak so once earned they stay)
    streak_badges = []
    for days_req, bname in config.STREAK_BADGES:
        earned = best_streak >= days_req
        missing = [] if earned else [f"{days_req - best_streak} more streak day(s) ({best_streak}/{days_req} best)"]
        streak_badges.append(
            {
                "name": bname,
                "days": days_req,
                "earned": earned,
                "missing": missing,
            }
        )

    # Tree badges (all topics in a level at least Basic)
    tree_badges = []
    for lvl in config.SKILL_TREE_LEVELS:
        tnames = [t["name"] for t in lvl["topics"]]
        not_basic = [tn for tn in tnames if not _is_at_least(topics[tn]["level"], "Basic")]
        earned = len(not_basic) == 0
        missing = [] if earned else [f"Basic needed: {', '.join(not_basic)}"]
        tree_badges.append(
            {
                "name": lvl["tree_badge"],
                "level": lvl["level"],
                "level_name": lvl["name"],
                "earned": earned,
                "missing": missing,
            }
        )

    return {
        "rank": current_rank["rank"],
        "rank_info": current_rank,
        "next_rank": next_rank,
        "rank_counts": rank_counts,
        "rank_progress": rank_progress,
        "unlocked_levels": unlocked_levels,
        "level_unlock_details": level_unlock_details,
        "company_badges": company_badges,
        "streak_badges": streak_badges,
        "tree_badges": tree_badges,
    }


def _upgrade_hint_best(current_hint: str, new_hint: str) -> str:
    """Upgrade effective hint only if new_hint is strictly better (never worse)."""
    if HINT_RANK[new_hint] < HINT_RANK[current_hint]:
        return new_hint
    return current_hint


def replay_state(conn: sqlite3.Connection, today: date) -> dict:
    """Replay all logged attempts in chronological order to compute XP, topics, and bosses."""
    problems = {
        r["id"]: {
            "id": r["id"],
            "name": r["name"],
            "link": r["link"],
            "difficulty": r["difficulty"],
            "notes": r["notes"],
            "topics": [],
            "effective_hint": None,
            "original_hint": None,
            "initial_xp": 0,
            "total_xp": 0,
            "solve_date": None,
            "time_minutes": None,
            "attempt_type": None,
            "is_boss": False,
        }
        for r in conn.execute("SELECT id, name, link, difficulty, notes FROM problem").fetchall()
    }

    for tr in conn.execute(
        "SELECT problem_id, topic, is_main FROM problem_topic ORDER BY is_main DESC, topic ASC"
    ).fetchall():
        if tr["problem_id"] in problems:
            problems[tr["problem_id"]]["topics"].append(tr["topic"])

    attempts = conn.execute(
        """
        SELECT id, problem_id, attempt_type, hint_category, time_minutes, outcome, attempt_date
        FROM attempt
        ORDER BY attempt_date ASC, id ASC
        """
    ).fetchall()

    # Pre-assign import pacing offsets per import_date in attempt id order
    import_boss_counts_by_date: dict[str, int] = {}
    boss_states: dict[int, dict] = {}
    overdue_events: list[dict] = []
    daily_xp_events: list[dict] = []
    attempt_xp_by_id: dict[int, int] = {}

    for att in attempts:
        pid = att["problem_id"]
        prob = problems.get(pid)
        if prob is None:
            continue

        att_date = date.fromisoformat(att["attempt_date"])
        att_type = att["attempt_type"]

        if att_type in ("solve", "import"):
            xp = calculate_attempt_xp(
                difficulty=prob["difficulty"],
                hint_category=att["hint_category"],
                time_minutes=att["time_minutes"],
                attempt_type=att_type,
            )
            attempt_xp_by_id[att["id"]] = xp
            prob["original_hint"] = att["hint_category"]
            prob["effective_hint"] = att["hint_category"]
            prob["initial_xp"] = xp
            prob["total_xp"] += xp
            prob["solve_date"] = att["attempt_date"]
            prob["time_minutes"] = att["time_minutes"]
            prob["attempt_type"] = att_type
            daily_xp_events.append(
                {"date": att_date, "xp": xp, "type": att_type, "problem_id": pid}
            )

            if is_boss_solve(
                difficulty=prob["difficulty"],
                hint_category=att["hint_category"],
                time_minutes=att["time_minutes"],
                attempt_type=att_type,
            ):
                prob["is_boss"] = True
                if att_type == "import":
                    idx = import_boss_counts_by_date.get(att["attempt_date"], 0)
                    import_boss_counts_by_date[att["attempt_date"]] = idx + 1
                    day_offset = config.IMPORT_REMATCH_START_DAYS + (
                        idx // config.IMPORT_REMATCH_PER_DAY
                    )
                    due_date = att_date + timedelta(days=day_offset)
                else:
                    due_date = att_date + timedelta(days=config.REMATCH_FIRST_DUE_DAYS)

                boss_states[pid] = {
                    "problem_id": pid,
                    "name": prob["name"],
                    "link": prob["link"],
                    "difficulty": prob["difficulty"],
                    "stage": 1,
                    "wins": 0,
                    "due_date": due_date,
                    "status": "pending",
                    "overdue_penalty_applied": False,
                    "last_attempt_date": None,
                }

        elif att_type == "rematch":
            bs = boss_states.get(pid)
            if bs is None or bs["status"] != "pending":
                continue

            # Check overdue penalty before processing a late attempt
            penalty_date = bs["due_date"] + timedelta(days=config.REMATCH_OVERDUE_GRACE_DAYS + 1)
            if not bs["overdue_penalty_applied"] and att_date >= penalty_date:
                penalty = config.REMATCH_OVERDUE_PENALTY_XP[prob["difficulty"]]
                bs["overdue_penalty_applied"] = True
                overdue_events.append(
                    {"date": penalty_date, "xp": -penalty, "problem_id": pid, "stage": bs["stage"]}
                )

            bs["last_attempt_date"] = att["attempt_date"]
            hint_used = att["hint_category"]
            is_win = (
                att["outcome"] != "failed"
                and hint_used in config.WIN_HINT_CATEGORIES
            )

            if is_win:
                xp = config.REMATCH_WIN_XP[prob["difficulty"]]
                attempt_xp_by_id[att["id"]] = xp
                prob["total_xp"] += xp
                prob["effective_hint"] = _upgrade_hint_best(prob["effective_hint"], hint_used)
                daily_xp_events.append(
                    {"date": att_date, "xp": xp, "type": "rematch", "problem_id": pid}
                )
                bs["wins"] += 1
                if bs["wins"] >= config.REMATCH_REQUIRED_WINS:
                    bs["status"] = "completed"
                else:
                    bs["stage"] = bs["wins"] + 1
                    bs["due_date"] = att_date + timedelta(
                        days=config.REMATCH_SECOND_DUE_DAYS_AFTER_WIN
                    )
                    bs["overdue_penalty_applied"] = False
            else:
                attempt_xp_by_id[att["id"]] = 0
                daily_xp_events.append(
                    {"date": att_date, "xp": 0, "type": "rematch_fail", "problem_id": pid}
                )
                bs["due_date"] = att_date + timedelta(days=config.REMATCH_FAIL_RETRY_DAYS)
                bs["overdue_penalty_applied"] = False

    # Evaluate overdue penalties for still-pending bosses as of `today`
    bosses_list: list[dict] = []
    due_bosses: list[dict] = []
    upcoming_bosses: list[dict] = []
    completed_bosses: list[dict] = []

    for pid, bs in boss_states.items():
        prob = problems[pid]
        if bs["status"] == "pending":
            penalty_date = bs["due_date"] + timedelta(days=config.REMATCH_OVERDUE_GRACE_DAYS + 1)
            if not bs["overdue_penalty_applied"] and today >= penalty_date:
                penalty = config.REMATCH_OVERDUE_PENALTY_XP[prob["difficulty"]]
                bs["overdue_penalty_applied"] = True
                overdue_events.append(
                    {"date": penalty_date, "xp": -penalty, "problem_id": pid, "stage": bs["stage"]}
                )

            item = {
                "problem_id": pid,
                "name": bs["name"],
                "link": bs["link"],
                "difficulty": bs["difficulty"],
                "topics": prob["topics"],
                "original_hint": prob["original_hint"],
                "effective_hint": prob["effective_hint"],
                "stage": bs["stage"],
                "wins": bs["wins"],
                "due_date": bs["due_date"].isoformat(),
                "is_due": today >= bs["due_date"],
                "is_overdue": today >= penalty_date,
                "overdue_penalty_applied": bs["overdue_penalty_applied"],
                "status": "pending",
            }
            bosses_list.append(item)
            if item["is_due"]:
                due_bosses.append(item)
            else:
                upcoming_bosses.append(item)
        else:
            completed_bosses.append(
                {
                    "problem_id": pid,
                    "name": bs["name"],
                    "difficulty": bs["difficulty"],
                    "effective_hint": prob["effective_hint"],
                    "status": "completed",
                }
            )

    bosses_list.sort(key=lambda b: (b["due_date"], b["problem_id"]))
    due_bosses.sort(key=lambda b: (b["due_date"], b["problem_id"]))
    upcoming_bosses.sort(key=lambda b: (b["due_date"], b["problem_id"]))

    # Compute daily goal XP (solves + rematch wins only), activity dates (solve/import/rematch),
    # heatmap XP (all positive XP earned), streaks, freezes, idle penalties, and total XP.
    daily_goal_xp_by_day: dict[date, int] = {}
    heatmap_xp_by_day: dict[date, int] = {}
    positive_xp_by_day: dict[date, int] = {}
    activity_dates: set[date] = set()

    for ev in daily_xp_events:
        d = ev["date"]
        activity_dates.add(d)
        positive_xp_by_day[d] = positive_xp_by_day.get(d, 0) + ev["xp"]
        heatmap_xp_by_day[d] = heatmap_xp_by_day.get(d, 0) + ev["xp"]
        if ev["type"] in ("solve", "rematch"):
            daily_goal_xp_by_day[d] = daily_goal_xp_by_day.get(d, 0) + ev["xp"]

    overdue_by_day: dict[date, int] = {}
    for ov in overdue_events:
        d = ov["date"]
        overdue_by_day[d] = overdue_by_day.get(d, 0) + ov["xp"]

    idle_events: list[dict] = []
    frozen_dates: list[str] = []
    streak = 0
    best_streak = 0
    freezes = 0
    consecutive_idle_days = 0
    total_xp = 0

    all_dates: list[date] = list(activity_dates) + list(overdue_by_day.keys())
    first_activity_date = min(activity_dates) if activity_dates else None
    if all_dates:
        start_day = min(all_dates)
        end_day = max(today, max(all_dates))
        cur = start_day
        while cur <= end_day:
            # Only apply events up through `today` for current XP / idle / streak state
            if cur <= today:
                total_xp = max(config.MIN_TOTAL_XP, total_xp + positive_xp_by_day.get(cur, 0))
                if cur in overdue_by_day:
                    total_xp = max(config.MIN_TOTAL_XP, total_xp + overdue_by_day[cur])

                # Idle penalty clock (only starts once there has been at least one activity)
                if cur in activity_dates:
                    consecutive_idle_days = 0
                elif first_activity_date is not None and cur > first_activity_date:
                    consecutive_idle_days += 1
                    if consecutive_idle_days > config.IDLE_DAYS_BEFORE_PENALTY:
                        penalty = config.IDLE_PENALTY_XP_PER_DAY
                        idle_events.append({"date": cur, "xp": -penalty})
                        total_xp = max(config.MIN_TOTAL_XP, total_xp - penalty)

                # Streak & freeze evaluation (imports do not count toward daily goal)
                day_goal_xp = daily_goal_xp_by_day.get(cur, 0)
                if day_goal_xp >= config.DAILY_GOAL_XP:
                    if streak == 0:
                        streak = 1
                        freezes = config.INITIAL_FREEZES
                    else:
                        streak += 1
                        if streak in config.FREEZE_MILESTONE_DAYS or (
                            streak > max(config.FREEZE_MILESTONE_DAYS)
                            and streak % config.FREEZE_RECURRING_INTERVAL_DAYS == 0
                        ):
                            freezes = min(config.MAX_FREEZES, freezes + 1)
                    best_streak = max(best_streak, streak)
                else:
                    # Today counts as missed only after midnight
                    if cur < today and streak > 0:
                        if freezes > 0:
                            freezes -= 1
                            frozen_dates.append(cur.isoformat())
                        else:
                            streak = 0
                            freezes = 0
            cur += timedelta(days=1)

    today_xp = daily_goal_xp_by_day.get(today, 0)
    daily_goal_met = today_xp >= config.DAILY_GOAL_XP

    few_easy = get_few_easy_topics(conn)
    topics: dict[str, dict] = {
        name: {
            "name": name,
            "is_few_easy": name in few_easy,
            "easy_qualifying": 0,
            "medium_no_hint": 0,
            "medium_qualifying": 0,
            "hard_qualifying": 0,
            "total_solved": 0,
            "level": "None",
        }
        for name in config.ALL_TOPICS
    }

    for prob in problems.values():
        eff_hint = prob["effective_hint"]
        if eff_hint is None:
            continue
        is_qualifying = eff_hint in config.TOPIC_QUALIFYING_HINTS
        is_no_hint = eff_hint == "None"
        diff = prob["difficulty"]

        for tname in prob["topics"]:
            entry = topics.get(tname)
            if entry is None:
                continue
            entry["total_solved"] += 1
            if diff == "Easy" and is_qualifying:
                entry["easy_qualifying"] += 1
            elif diff == "Medium":
                if is_no_hint:
                    entry["medium_no_hint"] += 1
                if is_qualifying:
                    entry["medium_qualifying"] += 1
            elif diff == "Hard" and is_qualifying:
                entry["hard_qualifying"] += 1

    for entry in topics.values():
        entry["level"] = _evaluate_topic_level(entry, entry["is_few_easy"])

    prog = _compute_rank_and_badges(total_xp, problems, topics, best_streak)

    return {
        "today": today.isoformat(),
        "total_xp": total_xp,
        "today_xp": today_xp,
        "daily_goal_xp": config.DAILY_GOAL_XP,
        "daily_goal_met": daily_goal_met,
        "streak": streak,
        "best_streak": best_streak,
        "freezes": freezes,
        "frozen_dates": frozen_dates,
        "idle_days": consecutive_idle_days,
        "idle_events": idle_events,
        "daily_goal_xp_by_day": {d.isoformat(): v for d, v in daily_goal_xp_by_day.items()},
        "heatmap_xp_by_day": {d.isoformat(): v for d, v in heatmap_xp_by_day.items()},
        "problem_count": len(problems),
        "problems": problems,
        "topics": topics,
        "few_easy_topics": few_easy,
        "attempt_xp": attempt_xp_by_id,
        "bosses": bosses_list,
        "due_bosses": due_bosses,
        "upcoming_bosses": upcoming_bosses,
        "completed_bosses": completed_bosses,
        "overdue_events": overdue_events,
        "daily_xp_events": daily_xp_events,
        **prog,
    }


def sync_rematch_table(conn: sqlite3.Connection, today: date) -> dict:
    """Recompute state via replay and persist current rematch queue state into the rematch table."""
    state = replay_state(conn, today)
    conn.execute("DELETE FROM rematch")
    for b in state["bosses"]:
        conn.execute(
            """
            INSERT INTO rematch (problem_id, stage, due_date, status, overdue_penalty_applied)
            VALUES (?, ?, ?, 'pending', ?)
            """,
            (
                b["problem_id"],
                b["stage"],
                b["due_date"],
                1 if b["overdue_penalty_applied"] else 0,
            ),
        )
    conn.commit()
    return state
