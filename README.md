# DSA Quest

A local, single-user tracker for placement prep. You solve problems on LeetCode, then log them here. The app turns those logs into XP, ranks, streaks, boss rematches, a 44-topic skill tree, and company-readiness badges.

It runs on your PC and opens in the browser at `http://127.0.0.1:5000`. No account, no server, and no internet required after setup. Progress is stored in a local SQLite database.

The goal is to cover the pattern set in about 200–250 problems. Rank **S** is sized for that range. **SS** and **SSS** take more.

## How it works

The database stores logs only: problems, topics, attempts, rematches, and settings. XP, ranks, streaks, topic levels, unlocks, and badges are **replayed from those logs in date order**. Editing or deleting a solve recalculates everything, so the numbers stay consistent.

Only solved problems are logged. The same problem link cannot be added twice. Query strings and `/description/` suffixes are stripped so `?q=...` variants still count as duplicates.

## Features

- **Dashboard** — current rank and every requirement toward the next rank, today’s XP against a 140 XP daily goal, streak and freezes, due bosses, and an 84-day activity heatmap.
- **Log a solve** — name, link, difficulty, main topic, extra topics, minutes taken, hint level, notes, and date. Required fields are checked before save.
- **History** — search, filter, edit, and delete. Deleting a log frees its link so it can be logged again.
- **Boss rematches** — hinted or slow solves become bosses. Win, fail, or leave them overdue; the queue updates from the rules below.
- **Skill tree** — 7 levels and 44 topics, each shown as locked, Basic, Intermediate, or Advanced. Problems on locked topics can still be logged; progress appears when the level unlocks. Levels stay unlocked.
- **Badges** — company readiness estimates, streak badges, and tree badges. A badge stays once earned. Locked badges show what is still missing.
- **Import** — preview a `DSA Sheet - Leetcode` CSV, then save. Summary rows, empty rows, unknown revision rates, and duplicates are caught before anything is written.
- **Backup** — download a full JSON backup (restorable) or a CSV of logs. Restore replaces the current database from that JSON file.
- **Light and dark theme** — preference is saved in the browser.

Company badges are labeled “roughly ready for”. They are game estimates, not official hiring criteria.

## Screens

| Route | Screen |
| --- | --- |
| `/` | Dashboard |
| `/log` | Log a solve |
| `/history` | Search, filter, edit, delete |
| `/bosses` | Due and upcoming rematches |
| `/skill-tree` | Topic levels and unlocks |
| `/badges` | Company, streak, and tree badges |
| `/import` | CSV import, JSON backup, CSV export, restore |

## XP

| Hint used | Easy | Medium | Hard |
| --- | --- | --- | --- |
| None | 30 | 70 | 130 |
| Pattern nudge | 20 | 45 | 80 |
| Approach | 10 | 22 | 40 |
| Full solution | 0 | 5 | 10 |

- Speed bonus: **+20** for a Hard solved with no hint in 45 minutes or less.
- A Hard solved from the full solution (10 XP) is worth less than an Easy with no hint (30 XP).
- No solve awards negative XP, and total XP never drops below 0.
- Tagging one solve with several topics counts the XP once. Every tagged topic still gets progress.
- Blank time is never treated as slow. Imports leave time blank and do not earn the speed bonus or a streak.

## Boss rematches

A solve becomes a boss if it used any hint, or if it was slow: Easy over 20 minutes, Medium over 35, Hard over 60.

- The first rematch is due **7 days** after the solve. The second is due **14 days** after you win the first (day 21 if you win on time).
- You win with **no hint** or only a **pattern nudge**. Being slow is allowed. Reward: Easy 10, Medium 25, Hard 45.
- Approach, full solution, or the **Failed** button: no XP, and the same rematch returns 7 days later.
- A win updates that problem’s effective hint to None or Pattern nudge, never to a worse hint. Original solve XP does not change.
- If you do not attempt it within 3 days of the due date, you lose Easy 5, Medium 10, or Hard 20 XP, once. It stays in the queue.
- Rematches do not count as new problems.
- Imported hinted problems are scheduled **3 per day**, starting 7 days after the import.

The rematch buttons stay off until the due date. The overdue penalty applies when the fourth day after the due date begins.

## Streaks

The daily goal is **140 XP** from solves and rematch wins (two unhinted Mediums).

- A new streak starts with 1 freeze. You earn another at days 7, 14, and 30, then every 30 days. You can hold at most 3.
- A freeze is used automatically on a missed day. A frozen day keeps the streak but does not add to it. With none left, the streak resets.
- Today counts as missed only after midnight.
- After 7 days in a row with no solve or rematch attempt, you lose **60 XP** for each further idle day.
- An import starts the idle clock. It does not start a streak.

## Ranks

Every column must be met. Medium and Hard counts exclude full-solution solves. Rank can drop if lost XP falls below the requirement. Unlocks and badges do not drop.

| Rank | XP | Medium | Hard | Topics at Basic | Intermediate | Advanced |
| --- | --- | --- | --- | --- | --- | --- |
| E | 0 | 0 | 0 | 0 | 0 | 0 |
| D | 600 | 10 | 0 | 2 | 0 | 0 |
| C | 1,500 | 25 | 2 | 4 | 2 | 0 |
| B | 3,500 | 50 | 5 | 8 | 5 | 0 |
| A | 6,000 | 80 | 12 | 11 | 9 | 0 |
| S | 9,000 | 110 | 20 | 15 | 13 | 1 |
| SS | 13,000 | 140 | 35 | 20 | 18 | 3 |
| SSS | 19,000 | 180 | 60 | 30 | 27 | 8 |

## Topic levels

- **Basic:** 5 Easy solves with at most a pattern nudge.
- **Intermediate:** Basic, plus either 3 Mediums with no hint or 5 Mediums with at most a pattern nudge.
- **Advanced:** Intermediate, plus 3 Hards with at most a pattern nudge.

Some topics have few Easy problems. For those, 3 Mediums with at most a pattern nudge count as Basic, and those Mediums can also count toward Intermediate. The default list is editable on the skill tree page and includes Sliding Window, Intervals, Queues, Backtracking, Tries, graph topics, most DP branches, Segment Tree, Fenwick, and String Matching.

### Skill tree

1. **Foundations (6):** Arrays & Strings, Hashing, Two Pointers, Sliding Window, Prefix Sums, Binary Search
2. **Linear Structures (5):** Sorting, Intervals, Linked Lists, Stacks, Queues
3. **Recursion & Bits (3):** Recursion, Backtracking, Bits
4. **Trees & Greedy (5):** Binary Trees, BST, Heaps, Tries, Greedy
5. **Graphs (6):** BFS, DFS, Topological Sort, Union-Find, Shortest Paths, MST
6. **Dynamic Programming (15):** Basics, 1D, Grid, Knapsack, Subsequences, Strings, State Machine, Partition, Interval, Tree DP, DAG, Bitmask, Digit, Game Theory, Probability
7. **Advanced (4):** Math, Segment Tree, Fenwick, String Matching

### Unlocking a level

| Level | Topics at Basic from the previous level | Medium | Hard |
| --- | --- | --- | --- |
| 2 | 3 from level 1 | 10 | 0 |
| 3 | 2 from level 2 | 30 | 0 |
| 4 | 2 from level 3 | 50 | 3 |
| 5 | 2 from level 4 | 75 | 8 |
| 6 | 3 from level 5 | 100 | 15 |
| 7 | 3 from level 6 | 130 | 25 |

## Badges

Each company badge includes every topic and count from the rows above it.

| Badge (SDE-1) | Topics at Intermediate | Medium | Hard |
| --- | --- | --- | --- |
| JPMorgan Chase | Arrays & Strings, Hashing, Two Pointers, Sliding Window | 30 | 0 |
| Oracle / PayPal | Binary Search, Linked Lists, Stacks | 45 | 3 |
| Walmart / Salesforce | Binary Trees, BST, Heaps | 65 | 8 |
| Amazon | BFS, DFS, Greedy | 90 | 15 |
| Microsoft / Adobe | Backtracking, DP Basics, DP 1D, DP Grid | 105 | 20 |
| Flipkart / Atlassian | DP Knapsack, DP Subsequences | 125 | 30 |
| Uber | Topological Sort, Union-Find, Shortest Paths | 140 | 40 |
| Google | Tries, plus 5 topics at Advanced (at least 1 DP) | 160 | 55 |

- **Streak:** 7 Spark, 30 Flame, 60 Blaze, 100 Inferno, 200 Eternal.
- **Tree** (every topic in that level at Basic): Foundation Stone, Chain Master, Recursion Mage, Forest Warden, Graph Navigator, DP Sage, Grandmaster.

## Requirements

- Windows 10 or later for the double-click launcher. The app itself is a local Flask server and can also be started with Python on other systems.
- [Python 3.10+](https://www.python.org/downloads/) on your `PATH`. The project uses built-in `list[str] | None` syntax.
- A browser. All pages, CSS, and JavaScript are served from this folder, so the app works with the network disconnected.

Dependencies, from `requirements.txt`:

- Flask
- pytest

## Setup

From the project folder in PowerShell or Command Prompt:

```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

On macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

The virtual environment is gitignored. Create it again after cloning.

## Run

Double-click `run.bat`, or from an activated virtual environment:

```bat
python app.py
```

`run.bat` uses `.venv\Scripts\python.exe` when that file exists, otherwise it uses `python` on your `PATH`. The server binds to `127.0.0.1:5000` and opens that address in your browser. Stop it with Ctrl+C in the console window.

The SQLite file is created on first launch at `data/dsa_quest.db`.

## Tests

With the virtual environment activated:

```bat
python -m pytest
```

Tests cover logging, XP, topic levels, CSV import, backup and restore, bosses, streaks, ranks, unlocks, badges, and the main screens. They use a clock that can be set to any date, so streak and rematch timing does not depend on the real calendar.

## CSV import

On **Import**, choose your sheet or paste it, preview, then confirm. The importer finds the header row that starts with `Sr. No.` and ignores the summary box and empty rows. If any row has an unknown revision rate, nothing is saved.

| CSV column | App field |
| --- | --- |
| Name | Name |
| Difficulty | Difficulty |
| Revision Rate | Hint category |
| Link | Link |
| Notes | Notes |
| Topic | Topics (the first one is the main topic) |

| Revision Rate (capitals ignored) | Hint category |
| --- | --- |
| Just see notes | None |
| Once a month | Pattern nudge |
| Once a week | Approach |
| Twice a week | Full solution |

Topic aliases include Array, String, Kadane’s, and Matrix → Arrays & Strings; Hashmap → Hashing; Two Pointer → Two Pointers; Prefix Sum → Prefix Sums; Sort → Sorting.

Imported rows use the import date, leave time blank, earn XP and topic progress, and do not earn streak progress or the speed bonus. Importing the same file again adds nothing.

A known sheet used as a fixture imports as 40 problems (17 Easy, 21 Medium, 2 Hard), 760 XP, 38 bosses, and rank E.

## Backup and restore

From the Import page:

- **JSON backup** — full restorable snapshot (`/export/backup.json`).
- **CSV export** — one row per log. Commas inside notes stay intact (`/export/logs.csv`).
- **Restore** — upload a JSON backup. This replaces the current logs with that file.

Keep backups somewhere outside the git repo. `data/`, `exports/`, `backups/`, `*.db`, `*.csv`, and `*backup*.json` are already listed in `.gitignore`.

## Project layout

```
DSA_Quest/
├── app.py                 # Starts Flask and opens the browser
├── run.bat                # Windows launcher
├── requirements.txt
├── app/
│   ├── config.py          # Every tunable number and the skill tree
│   ├── clock.py           # System clock; tests can freeze the date
│   ├── db.py              # SQLite schema and log validation
│   ├── engine.py          # Replay: XP, ranks, streaks, bosses, badges
│   ├── io_utils.py        # CSV import, JSON backup, CSV export
│   ├── routes.py          # Pages and form actions
│   ├── static/            # CSS and JavaScript
│   └── templates/         # HTML screens
├── tests/                 # pytest suite
└── data/                  # Created at runtime; not committed
```

Tables: `problem`, `problem_topic`, `attempt` (`solve`, `import`, or `rematch`), `rematch`, and `setting`.

## Configuration

All starting numbers live in [`app/config.py`](app/config.py): the XP table, speed bonus, slow thresholds, rematch timing, daily goal, freeze caps, idle penalty, rank table, topic thresholds, skill tree, unlock rules, badges, and CSV aliases.

Change a value there and restart the app. Derived stats are recalculated from the logs, so you do not need to migrate old XP rows.

Host and port defaults are `127.0.0.1` and `5000` in that same file.

## What stays off GitHub

Do not commit:

- `data/dsa_quest.db` and other SQLite files
- your LeetCode CSV
- JSON backups and CSV exports
- `.venv/`

Clone the repo, create the virtual environment, install requirements, and start the app. Your logs stay on the machine that created them unless you copy a backup yourself.
