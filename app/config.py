from pathlib import Path

# Base paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DEFAULT_DB_PATH = DATA_DIR / "dsa_quest.db"

# Server defaults
HOST = "127.0.0.1"
PORT = 5000

# Core enums / categories
DIFFICULTIES = ("Easy", "Medium", "Hard")
HINT_CATEGORIES = ("None", "Pattern nudge", "Approach", "Full solution")
WIN_HINT_CATEGORIES = ("None", "Pattern nudge")
TOPIC_QUALIFYING_HINTS = ("None", "Pattern nudge")

# XP matrix: hint category -> difficulty -> XP
XP_TABLE = {
    "None": {"Easy": 30, "Medium": 70, "Hard": 130},
    "Pattern nudge": {"Easy": 20, "Medium": 45, "Hard": 80},
    "Approach": {"Easy": 10, "Medium": 22, "Hard": 40},
    "Full solution": {"Easy": 0, "Medium": 5, "Hard": 10},
}

# Speed bonus for unhinted Hard solves
HARD_SPEED_BONUS_XP = 20
HARD_SPEED_BONUS_MAX_MINUTES = 45

# Minimum XP floor
MIN_SOLVE_XP = 0
MIN_TOTAL_XP = 0

# Slow solve thresholds (minutes, strictly greater triggers boss status)
SLOW_THRESHOLDS_MINUTES = {
    "Easy": 20,
    "Medium": 35,
    "Hard": 60,
}

# Boss rematches
REMATCH_FIRST_DUE_DAYS = 7
REMATCH_SECOND_DUE_DAYS_AFTER_WIN = 14
REMATCH_FAIL_RETRY_DAYS = 7
REMATCH_WIN_XP = {"Easy": 10, "Medium": 25, "Hard": 45}
REMATCH_OVERDUE_GRACE_DAYS = 3  # Penalty applies when day (due + 4) begins
REMATCH_OVERDUE_PENALTY_XP = {"Easy": 5, "Medium": 10, "Hard": 20}
REMATCH_REQUIRED_WINS = 2

# Import rematch pacing
IMPORT_REMATCH_START_DAYS = 7
IMPORT_REMATCH_PER_DAY = 3

# Streaks and inactivity
DAILY_GOAL_XP = 140
INITIAL_FREEZES = 1
MAX_FREEZES = 3
FREEZE_MILESTONE_DAYS = (7, 14, 30)
FREEZE_RECURRING_INTERVAL_DAYS = 30
IDLE_DAYS_BEFORE_PENALTY = 7
IDLE_PENALTY_XP_PER_DAY = 60

# Overall ranks (ordered lowest to highest)
# Medium and Hard counts exclude full-solution effective hints.
RANKS = (
    {"rank": "E", "xp": 0, "medium": 0, "hard": 0, "basic": 0, "intermediate": 0, "advanced": 0},
    {"rank": "D", "xp": 600, "medium": 10, "hard": 0, "basic": 2, "intermediate": 0, "advanced": 0},
    {"rank": "C", "xp": 1500, "medium": 25, "hard": 2, "basic": 4, "intermediate": 2, "advanced": 0},
    {"rank": "B", "xp": 3500, "medium": 50, "hard": 5, "basic": 8, "intermediate": 5, "advanced": 0},
    {"rank": "A", "xp": 6000, "medium": 80, "hard": 12, "basic": 11, "intermediate": 9, "advanced": 0},
    {"rank": "S", "xp": 9000, "medium": 110, "hard": 20, "basic": 15, "intermediate": 13, "advanced": 1},
    {"rank": "SS", "xp": 13000, "medium": 140, "hard": 35, "basic": 20, "intermediate": 18, "advanced": 3},
    {"rank": "SSS", "xp": 19000, "medium": 180, "hard": 60, "basic": 30, "intermediate": 27, "advanced": 8},
)

# Topic level requirements
TOPIC_BASIC_EASY_COUNT = 5
TOPIC_FEW_EASY_BASIC_MEDIUM_COUNT = 3
TOPIC_INTERMEDIATE_NO_HINT_MEDIUM_COUNT = 3
TOPIC_INTERMEDIATE_MAX_NUDGE_MEDIUM_COUNT = 5
TOPIC_ADVANCED_HARD_COUNT = 3

# Skill tree: 7 levels, 44 topics
SKILL_TREE_LEVELS = (
    {
        "level": 1,
        "name": "Foundations",
        "tree_badge": "Foundation Stone",
        "topics": (
            {"name": "Arrays & Strings", "short_name": "Arrays & Strings", "description": "traversal, in-place, Kadane"},
            {"name": "Hashing", "short_name": "Hashing", "description": "frequency maps, sets"},
            {"name": "Two Pointers", "short_name": "Two Pointers", "description": "opposite ends, fast and slow"},
            {"name": "Sliding Window", "short_name": "Sliding Window", "description": "fixed, variable"},
            {"name": "Prefix Sums", "short_name": "Prefix Sums", "description": "1D, 2D, difference array"},
            {"name": "Binary Search", "short_name": "Binary Search", "description": "bounds, rotated, search on answer"},
        ),
    },
    {
        "level": 2,
        "name": "Linear Structures",
        "tree_badge": "Chain Master",
        "topics": (
            {"name": "Sorting", "short_name": "Sorting", "description": "merge, quick, counting, comparators"},
            {"name": "Intervals", "short_name": "Intervals", "description": "merge, insert, sweep line"},
            {"name": "Linked Lists", "short_name": "Linked Lists", "description": "reverse, cycle, merge"},
            {"name": "Stacks", "short_name": "Stacks", "description": "parentheses, monotonic"},
            {"name": "Queues", "short_name": "Queues", "description": "deque, monotonic"},
        ),
    },
    {
        "level": 3,
        "name": "Recursion & Bits",
        "tree_badge": "Recursion Mage",
        "topics": (
            {"name": "Recursion", "short_name": "Recursion", "description": "base case, call stack, divide and conquer"},
            {"name": "Backtracking", "short_name": "Backtracking", "description": "subsets, permutations, combinations, N-Queens, Sudoku, word search"},
            {"name": "Bits", "short_name": "Bits", "description": "XOR, masks, set bits"},
        ),
    },
    {
        "level": 4,
        "name": "Trees & Greedy",
        "tree_badge": "Forest Warden",
        "topics": (
            {"name": "Binary Trees", "short_name": "Binary Trees", "description": "traversals, height, diameter, LCA"},
            {"name": "BST", "short_name": "BST", "description": "search, insert, delete, validate"},
            {"name": "Heaps", "short_name": "Heaps", "description": "top K, merge K, two heaps"},
            {"name": "Tries", "short_name": "Tries", "description": "prefix search, max XOR"},
            {"name": "Greedy", "short_name": "Greedy", "description": "scheduling, jump game, exchange argument"},
        ),
    },
    {
        "level": 5,
        "name": "Graphs",
        "tree_badge": "Graph Navigator",
        "topics": (
            {"name": "BFS", "short_name": "BFS", "description": "levels, multi-source"},
            {"name": "DFS", "short_name": "DFS", "description": "components, cycles, flood fill"},
            {"name": "Topological Sort", "short_name": "Topological Sort", "description": "Kahn, DFS"},
            {"name": "Union-Find", "short_name": "Union-Find", "description": "path compression, union by size"},
            {"name": "Shortest Paths", "short_name": "Shortest Paths", "description": "BFS, 0-1 BFS, Dijkstra, Bellman-Ford, Floyd-Warshall"},
            {"name": "MST", "short_name": "MST", "description": "Kruskal, Prim"},
        ),
    },
    {
        "level": 6,
        "name": "Dynamic Programming",
        "tree_badge": "DP Sage",
        "topics": (
            {"name": "DP Basics", "short_name": "Basics", "description": "memoization, tabulation, space saving"},
            {"name": "DP 1D", "short_name": "1D", "description": "climbing stairs, house robber"},
            {"name": "DP Grid", "short_name": "Grid", "description": "unique paths, min path sum"},
            {"name": "DP Knapsack", "short_name": "Knapsack", "description": "0/1, unbounded, bounded"},
            {"name": "DP Subsequences", "short_name": "Subsequences", "description": "LIS, LCS, edit distance"},
            {"name": "DP Strings", "short_name": "Strings", "description": "palindromes, word break, wildcard"},
            {"name": "DP State Machine", "short_name": "State Machine", "description": "stocks"},
            {"name": "DP Partition", "short_name": "Partition", "description": "split array, palindrome cuts"},
            {"name": "DP Interval", "short_name": "Interval", "description": "matrix chain, burst balloons"},
            {"name": "Tree DP", "short_name": "Tree DP", "description": "max path sum, rerooting"},
            {"name": "DP DAG", "short_name": "DAG", "description": "longest path, counting paths"},
            {"name": "DP Bitmask", "short_name": "Bitmask", "description": "TSP, assignment"},
            {"name": "DP Digit", "short_name": "Digit", "description": "counting by property"},
            {"name": "DP Game Theory", "short_name": "Game Theory", "description": "stone game, minimax"},
            {"name": "DP Probability", "short_name": "Probability", "description": "expected value"},
        ),
    },
    {
        "level": 7,
        "name": "Advanced",
        "tree_badge": "Grandmaster",
        "topics": (
            {"name": "Math", "short_name": "Math", "description": "GCD, sieve, modular, fast power, nCr"},
            {"name": "Segment Tree", "short_name": "Segment Tree", "description": "query, update, lazy"},
            {"name": "Fenwick", "short_name": "Fenwick", "description": "prefix queries, inversions"},
            {"name": "String Matching", "short_name": "String Matching", "description": "KMP, Z, rolling hash"},
        ),
    },
)

ALL_TOPICS = tuple(
    topic["name"]
    for level in SKILL_TREE_LEVELS
    for topic in level["topics"]
)

DP_TOPICS = tuple(
    topic["name"]
    for level in SKILL_TREE_LEVELS
    if level["level"] == 6
    for topic in level["topics"]
)

# Default editable list of topics where 3 Mediums (<= pattern nudge) count as Basic
FEW_EASY_TOPICS = (
    "Sliding Window",
    "Intervals",
    "Queues",
    "Backtracking",
    "Tries",
    "Topological Sort",
    "Union-Find",
    "Shortest Paths",
    "MST",
    "DP Grid",
    "DP Knapsack",
    "DP Subsequences",
    "DP Strings",
    "DP State Machine",
    "DP Partition",
    "DP Interval",
    "Tree DP",
    "DP DAG",
    "DP Bitmask",
    "DP Digit",
    "DP Game Theory",
    "DP Probability",
    "Segment Tree",
    "Fenwick",
    "String Matching",
)

# Level unlock rules: level -> requirements
LEVEL_UNLOCK_RULES = {
    2: {"prev_level": 1, "basic_needed": 3, "medium": 10, "hard": 0},
    3: {"prev_level": 2, "basic_needed": 2, "medium": 30, "hard": 0},
    4: {"prev_level": 3, "basic_needed": 2, "medium": 50, "hard": 3},
    5: {"prev_level": 4, "basic_needed": 2, "medium": 75, "hard": 8},
    6: {"prev_level": 5, "basic_needed": 3, "medium": 100, "hard": 15},
    7: {"prev_level": 6, "basic_needed": 3, "medium": 130, "hard": 25},
}

# Company badges (SDE-1, cumulative topics & counts from all rows above)
COMPANY_BADGES = (
    {
        "name": "JPMorgan Chase",
        "topics_intermediate": ("Arrays & Strings", "Hashing", "Two Pointers", "Sliding Window"),
        "medium": 30,
        "hard": 0,
    },
    {
        "name": "Oracle / PayPal",
        "topics_intermediate": ("Binary Search", "Linked Lists", "Stacks"),
        "medium": 45,
        "hard": 3,
    },
    {
        "name": "Walmart / Salesforce",
        "topics_intermediate": ("Binary Trees", "BST", "Heaps"),
        "medium": 65,
        "hard": 8,
    },
    {
        "name": "Amazon",
        "topics_intermediate": ("BFS", "DFS", "Greedy"),
        "medium": 90,
        "hard": 15,
    },
    {
        "name": "Microsoft / Adobe",
        "topics_intermediate": ("Backtracking", "DP Basics", "DP 1D", "DP Grid"),
        "medium": 105,
        "hard": 20,
    },
    {
        "name": "Flipkart / Atlassian",
        "topics_intermediate": ("DP Knapsack", "DP Subsequences"),
        "medium": 125,
        "hard": 30,
    },
    {
        "name": "Uber",
        "topics_intermediate": ("Topological Sort", "Union-Find", "Shortest Paths"),
        "medium": 140,
        "hard": 40,
    },
    {
        "name": "Google",
        "topics_intermediate": ("Tries",),
        "medium": 160,
        "hard": 55,
        "advanced_topics_needed": 5,
        "advanced_dp_needed": 1,
    },
)

# Streak badges: (days, name)
STREAK_BADGES = (
    (7, "Spark"),
    (30, "Flame"),
    (60, "Blaze"),
    (100, "Inferno"),
    (200, "Eternal"),
)

# CSV import settings
CSV_HEADER_MARKER = "Sr. No."
CSV_REVISION_RATE_TO_HINT = {
    "just see notes": "None",
    "once a month": "Pattern nudge",
    "once a week": "Approach",
    "twice a week": "Full solution",
}
CSV_TOPIC_ALIASES = {
    "array": "Arrays & Strings",
    "arrays": "Arrays & Strings",
    "string": "Arrays & Strings",
    "strings": "Arrays & Strings",
    "kadane's": "Arrays & Strings",
    "kadane\u2019s": "Arrays & Strings",
    "kadanes": "Arrays & Strings",
    "kadane": "Arrays & Strings",
    "matrix": "Arrays & Strings",
    "hashmap": "Hashing",
    "hash map": "Hashing",
    "two pointer": "Two Pointers",
    "two pointers": "Two Pointers",
    "prefix sum": "Prefix Sums",
    "prefix sums": "Prefix Sums",
    "sort": "Sorting",
    "sorting": "Sorting",
}
