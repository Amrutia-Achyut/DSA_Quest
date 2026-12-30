# DSA Quest: Build Spec

Version 1 · 30 December 2026

## Overview

An offline, single-user Windows 10 app for placement prep. You solve on LeetCode, then log the solve here. The goal is all patterns in about 200–250 problems. All numbers below are starting values and must live in one config file.

**Suggested stack:** Python 3, Flask, SQLite and plain HTML, CSS and JavaScript. The app runs on your PC and opens in your browser with no internet; keep all files local. You start it by double-clicking `run.bat`. AI tools handle this stack well, pytest checks the rules, and Antigravity’s browser agent can test the screens.

**Core rule:** store only the logs. Calculate XP, ranks, streaks and badges by replaying them in date order, so edits and deletes stay correct.

## Logging

Fields: name, link, difficulty, main topic, other topics, time taken in minutes (typed manually), hint category, notes, date.

- Only solved problems are logged.
- The same link cannot be added twice.
- All tagged topics get progress.
- Logs can be edited and deleted.

## XP

| Hint used | Easy | Medium | Hard |
| --- | --- | --- | --- |
| None | 30 | 70 | 130 |
| Pattern nudge | 20 | 45 | 80 |
| Approach | 10 | 22 | 40 |
| Full solution | 0 | 5 | 10 |

- Speed bonus: +20 for a Hard solved with no hint in 45 minutes or less.
- A Hard with the full solution (10) is worth less than an Easy with no hint (30).
- No solve goes below 0 XP, and total XP never goes below 0.

## Boss rematches

- A solve becomes a boss if it used any hint or was slow (Easy over 20 min, Medium over 35, Hard over 60).
- The first rematch is due 7 days after the solve. The second is due 14 days after you win the first (day 21 if on time).
- You win by solving with no hint or only a pattern nudge. Being slow is allowed. Reward: Easy 10, Medium 25, Hard 45.
- Using the approach or full solution, or not solving it, is a fail: no XP, and the same rematch returns 7 days later. The app needs a **Failed** button.
- Winning a rematch changes that problem’s hint level to the one you won with (None or Pattern nudge), never to a worse one, for topic levels (Easy wins count toward Basic) and rank Medium and Hard counts. The XP from the original solve does not change, so keep the original hint in the log.
- If not attempted within 3 days of the due date, lose Easy 5, Medium 10 or Hard 20 XP, once. It stays in the queue.
- Rematches do not count as new problems.

## Streaks and inactivity

- Daily goal: 140 XP (two unhinted Mediums) from solves and rematches.
- A new streak starts with 1 freeze. Earn another at days 7, 14 and 30, then every 30 days. Hold at most 3.
- A freeze is used automatically on a missed day. With none left, the streak resets.
- After 7 days in a row with no solve or rematch attempt, lose 60 XP for each further idle day.

## Overall rank

All columns must be met. Medium and Hard counts exclude full-solution solves. Rank can drop when lost XP falls below the requirement.

| Rank | XP | Medium | Hard | Topics at Basic | Topics at Intermediate | Topics at Advanced |
| --- | --- | --- | --- | --- | --- | --- |
| E | 0 | 0 | 0 | 0 | 0 | 0 |
| D | 600 | 10 | 0 | 2 | 0 | 0 |
| C | 1,500 | 25 | 2 | 4 | 2 | 0 |
| B | 3,500 | 50 | 5 | 8 | 5 | 0 |
| A | 6,000 | 80 | 12 | 11 | 9 | 0 |
| S | 9,000 | 110 | 20 | 15 | 13 | 1 |
| SS | 13,000 | 140 | 35 | 20 | 18 | 3 |
| SSS | 19,000 | 180 | 60 | 30 | 27 | 8 |

S is meant to be reachable in about 200–250 problems. SS and SSS need more.

## Topic levels

- **Basic:** 5 Easy solves with at most a pattern nudge.
- **Intermediate:** Basic, plus either 3 Mediums with no hint or 5 Mediums with at most a pattern nudge.
- **Advanced:** Intermediate, plus 3 Hards with at most a pattern nudge.
- **Topics with few Easy problems:** 3 Mediums with at most a pattern nudge count as Basic. These can also count toward Intermediate. Start with this list and keep it editable: Sliding Window, Intervals, Queues, Backtracking, Tries, Topological Sort, Union-Find, Shortest Paths, MST, all DP except Basics and 1D, Segment Tree, Fenwick and String Matching.

## Skill tree

There are 44 topics. Each DP branch counts as one topic. Subtopics appear as descriptions.

1. **Foundations (6):** Arrays & Strings (traversal, in-place, Kadane), Hashing (frequency maps, sets), Two Pointers (opposite ends, fast and slow), Sliding Window (fixed, variable), Prefix Sums (1D, 2D, difference array), Binary Search (bounds, rotated, search on answer)
2. **Linear Structures (5):** Sorting (merge, quick, counting, comparators), Intervals (merge, insert, sweep line), Linked Lists (reverse, cycle, merge), Stacks (parentheses, monotonic), Queues (deque, monotonic)
3. **Recursion & Bits (3):** Recursion (base case, call stack, divide and conquer), Backtracking (subsets, permutations, combinations, N-Queens, Sudoku, word search), Bits (XOR, masks, set bits)
4. **Trees & Greedy (5):** Binary Trees (traversals, height, diameter, LCA), BST (search, insert, delete, validate), Heaps (top K, merge K, two heaps), Tries (prefix search, max XOR), Greedy (scheduling, jump game, exchange argument)
5. **Graphs (6):** BFS (levels, multi-source), DFS (components, cycles, flood fill), Topological Sort (Kahn, DFS), Union-Find (path compression, union by size), Shortest Paths (BFS, 0-1 BFS, Dijkstra, Bellman-Ford, Floyd-Warshall), MST (Kruskal, Prim)
6. **Dynamic Programming (15):** Basics (memoization, tabulation, space saving), 1D (climbing stairs, house robber), Grid (unique paths, min path sum), Knapsack (0/1, unbounded, bounded), Subsequences (LIS, LCS, edit distance), Strings (palindromes, word break, wildcard), State Machine (stocks), Partition (split array, palindrome cuts), Interval (matrix chain, burst balloons), Tree DP (max path sum, rerooting), DAG (longest path, counting paths), Bitmask (TSP, assignment), Digit (counting by property), Game Theory (stone game, minimax), Probability (expected value)
7. **Advanced (4):** Math (GCD, sieve, modular, fast power, nCr), Segment Tree (query, update, lazy), Fenwick (prefix queries, inversions), String Matching (KMP, Z, rolling hash)

### Unlocking

| Level | Topics at Basic needed | Medium | Hard |
| --- | --- | --- | --- |
| 2 | 3 from level 1 | 10 | 0 |
| 3 | 2 from level 2 | 30 | 0 |
| 4 | 2 from level 3 | 50 | 3 |
| 5 | 2 from level 4 | 75 | 8 |
| 6 | 3 from level 5 | 100 | 15 |
| 7 | 3 from level 6 | 130 | 25 |

Problems from locked topics can still be logged. Their topic progress is saved and shows on unlock. Once unlocked, a level stays unlocked.

## Badges

Company badges are game estimates of readiness, not official company criteria. Each badge includes all topics and counts from the rows above it. Label them “roughly ready for”.

| Badge (SDE-1) | Topics at Intermediate | Medium | Hard |
| --- | --- | --- | --- |
| JPMorgan Chase | Arrays, Hashing, Two Pointers, Sliding Window | 30 | 0 |
| Oracle / PayPal | Binary Search, Linked Lists, Stacks | 45 | 3 |
| Walmart / Salesforce | Binary Trees, BST, Heaps | 65 | 8 |
| Amazon | BFS, DFS, Greedy | 90 | 15 |
| Microsoft / Adobe | Backtracking, DP Basics, 1D, Grid | 105 | 20 |
| Flipkart / Atlassian | Knapsack, Subsequences | 125 | 30 |
| Uber | Topological Sort, Union-Find, Shortest Paths | 140 | 40 |
| Google | Tries, plus 5 topics at Advanced (at least 1 DP) | 160 | 55 |

- **Streak badges:** 7 Spark, 30 Flame, 60 Blaze, 100 Inferno, 200 Eternal.
- **Tree badges (all topics in a level at Basic):** Foundation Stone, Chain Master, Recursion Mage, Forest Warden, Graph Navigator, DP Sage, Grandmaster.
- A badge stays once earned.

## Screens and style

Clean and minimal, with white as the primary colour and gold as the secondary. Use dark text for readability. No character art, popups or shiny effects.

1. **Dashboard (top priority):** current rank at the very top with progress for every requirement. Below it: today’s XP against the goal, streak and freezes, due bosses, activity heatmap and a quick log button.
2. **Log form**
3. **Skill tree:** locked, Basic, Intermediate and Advanced states.
4. **Badges:** earned and locked, with what is missing.
5. **History:** search, filter, edit, delete.

## Import, export and data

The importer reads your `DSA Sheet - Leetcode` CSV. It finds the header row starting at `Sr. No.` and ignores the summary box and empty rows. It shows a preview before saving.

| CSV column | App field |
| --- | --- |
| Name | Name |
| Difficulty | Difficulty |
| Revision Rate | Hint category |
| Link | Link |
| Notes | Notes |
| Topic | Topics (the first one is the main topic) |

| Revision Rate (ignore capitals) | Hint category |
| --- | --- |
| Just see notes | None |
| Once a month | Pattern nudge |
| Once a week | Approach |
| Twice a week | Full solution |

- **Topic names:** Array, String, Kadane’s and Matrix become Arrays & Strings. Hashmap becomes Hashing, Two Pointer becomes Two Pointers, Prefix Sum becomes Prefix Sums, and Sort becomes Sorting.
- **Links:** save only the problem address, without `?q=...` or `/description/`, so duplicates are caught.
- **Date and time:** use the import date and leave time blank. A blank time is never counted as slow.
- **Rewards:** imports earn XP and topic progress, but no streak or speed bonus.
- **Rematches:** hinted imports are due 3 per day, starting 7 days after import.
- **Expected result (use as a test):** 40 problems (17 Easy, 21 Medium, 2 Hard), 760 XP, 38 bosses and rank E.
- **Backup:** export a full JSON backup (restorable) and a CSV of logs.
- Keep the database, your CSV and exports out of GitHub.

Tables: `problem`, `problem_topic`, `attempt` (solve, import or rematch), `rematch`, `setting`.

## Build order for Antigravity

Give Antigravity one step at a time. Ask it to write that step’s tests in pytest first, then the code. A step is done when its tests and all earlier tests pass. Check screen tests with the browser agent or by hand. In the tests, **Day 0** is the date of the first solve.

### Step 0: Project setup

Build: folder structure, a Flask start page, `run.bat`, one config file for all numbers, `.gitignore`, pytest, and a clock that tests can set to any date.

| Test | Expected result |
| --- | --- |
| Double-click `run.bat` with internet off | The start page opens |
| Run pytest | It runs with no errors |
| Set the test clock to Day 30 | The app treats Day 30 as today |
| Create a database and a CSV, then run `git status` | Neither file is listed |

### Step 1: Database and logging

Build: the tables, log form, history with search and filter, edit and delete.

| Test | Expected result |
| --- | --- |
| Log a problem, then restart the app | The log is still there |
| Log the same link with `?q=abc` added | Refused as a duplicate |
| Leave name, link, difficulty, main topic or hint empty | Refused with a message naming the field |
| Enter a time of -5 minutes | Refused |
| Edit the difficulty from Easy to Medium | History shows Medium after a restart |
| Delete a log | It disappears and its link can be added again |

### Step 2: XP and topic levels

Build: XP calculation and topic levels, both replayed from the logs.

| Test | Expected result |
| --- | --- |
| Easy, no hint | 30 XP |
| Easy, full solution | 0 XP |
| Medium, approach | 22 XP |
| Hard, no hint, 45 min | 150 XP |
| Hard, no hint, 46 min | 130 XP |
| Hard, pattern nudge, 30 min | 80 XP |
| One solve tagged with two topics | XP counted once, both topics progress |
| 5 Easy with pattern nudge in one topic | Basic |
| 4 Easy with no hint and 1 with approach | Not Basic |
| Basic, plus 3 Medium with no hint | Intermediate |
| Basic, plus 2 Medium with no hint and 2 with nudge | Not Intermediate |
| Basic, plus 2 Medium with no hint and 3 with nudge | Intermediate |
| Intermediate, plus 3 Hard with nudge | Advanced |
| 3 Hard with no hint but no Intermediate | Not Advanced |
| Backtracking: 3 Medium with nudge | Basic |
| Change a logged hint from none to full | XP and topic level recalculate |

### Step 3: CSV import, backup and export

Build: CSV preview and import, JSON backup and restore, CSV export.

| Test | Expected result |
| --- | --- |
| Preview your CSV | 40 rows; summary box and empty rows ignored |
| Import it | 17 Easy, 21 Medium, 2 Hard, 760 XP |
| Check the Two Sum link | Saved as `https://leetcode.com/problems/two-sum/` |
| Import the same file again | Nothing added |
| Import a row with an unknown Revision Rate | The preview flags it and nothing is saved |
| Back up, delete all data, restore | Same logs and same XP |
| Export CSV | One row per log, with commas in notes intact |

### Step 4: Boss rematches

Build: boss detection, due list, win and fail buttons, hint upgrade and overdue penalty. The rematch button stays off until the due date. The overdue penalty applies when the fourth day after the due date begins.

Use a Medium solved on Day 0 with approach unless a row says otherwise. Each row starts fresh.

| Test | Expected result |
| --- | --- |
| Look on Day 6, then Day 7 | Not due, then due |
| Win on Day 7 with nudge | +25 XP, hint becomes nudge, next due Day 21 |
| Win on Day 9 with no hint | Next due Day 23 |
| Use approach on Day 7 | 0 XP, hint stays approach, due again Day 14 |
| No attempt by Day 11 | -10 XP once; still -10 on Day 15 |
| Easy, no hint, 20 min | Not a boss |
| Easy, no hint, 21 min | Boss |
| Slow no-hint boss, won with nudge | Hint stays none |
| Win both rematches | Boss removed; problem counts unchanged |
| Import your CSV on Day 0 | 38 bosses: 3 due per day from Day 7, the last 2 on Day 19 |

### Step 5: Streaks and inactivity

Build: daily goal, streak, freezes and idle penalty. A frozen day keeps the streak but does not add to it. Today counts as missed only after midnight. An import starts the idle clock but not a streak.

| Test | Expected result |
| --- | --- |
| Two unhinted Mediums in one day | 140 XP, goal met |
| One Medium with no hint and one with nudge | 115 XP, goal not met |
| Meet the goal 7 days in a row | Streak 7, 2 freezes |
| Meet it 14 days, then 30 days | 3 freezes, never more |
| Meet it 3 days, then miss 1 | Streak 3, 0 freezes |
| Miss another day | Streak 0 |
| Meet the goal again | Streak 1, 1 freeze |
| Last activity Day 0, idle through Day 7 | No XP lost |
| Stay idle through Day 10, starting with 500 XP and no bosses | 320 XP |
| Lose more XP than you have | XP stays at 0 |

### Step 6: Ranks, unlocks and badges

Build: overall rank, level unlocks, company, streak and tree badges.

| Test | Expected result |
| --- | --- |
| 600 XP, 10 Medium, 2 Basic topics | Rank D |
| Same with 599 XP | Rank E |
| 10 Medium, one of them with full solution | Only 9 count |
| All S numbers met, no Advanced topic | Rank A |
| A penalty takes XP below the current rank | Rank drops; levels and badges stay |
| 3 level 1 topics Basic and 9 Medium | Level 2 locked |
| Add a 10th Medium | Level 2 unlocked |
| Log a locked topic, then unlock it | Earlier progress appears |
| JPMorgan topics Intermediate with 29, then 30 Medium | Locked, then earned |
| Import your CSV | Rank E |
| Then win all 15 Easy rematches on time with no hint | Arrays & Strings and Two Pointers are Basic; rank D |

### Step 7: Dashboard, screens and polish

Build: dashboard, skill tree and badge screens, and the white and gold style.

| Test | Expected result |
| --- | --- |
| Open the dashboard | Current rank is at the very top |
| Check the next rank | Each requirement shows current and needed values |
| Log a solve | Today’s XP, rank progress and heatmap update |
| Open the skill tree | Locked, Basic, Intermediate and Advanced look different |
| Open a locked badge | It shows what is missing |
| Rank up or earn a badge | No popup or shiny effect |
| Shrink the window to half the screen | No overlapping text or sideways scrolling |
| Use every screen with internet off | Everything loads |
