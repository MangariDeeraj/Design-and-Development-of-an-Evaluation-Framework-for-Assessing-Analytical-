
import sqlite3
import json
from pathlib import Path


# =========================================
# DATABASE CONFIGURATION
# =========================================

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "research_assistant.db"


# =========================================
# DATABASE CONNECTION
# =========================================

def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


# =========================================
# INITIALIZE DATABASE
# =========================================

def init_db():
    """Create database tables without deleting existing records."""

    with get_connection() as connection:

        # Existing evaluation table
        connection.execute("""
            CREATE TABLE IF NOT EXISTS evaluations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                ai_name TEXT NOT NULL,
                answer TEXT NOT NULL,
                scores TEXT NOT NULL,
                total_score INTEGER NOT NULL,
                maximum_score INTEGER NOT NULL DEFAULT 40,
                percentage REAL NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Preserve compatibility with older databases
        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(evaluations)"
            ).fetchall()
        }

        if "maximum_score" not in columns:
            connection.execute("""
                ALTER TABLE evaluations
                ADD COLUMN maximum_score INTEGER NOT NULL DEFAULT 40
            """)

        # New users table
        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.commit()

    print(f"Database ready: {DATABASE_PATH}")


# =========================================
# USER FUNCTIONS
# =========================================

def create_user(username, password_hash):
    """Create a new user account."""

    try:
        with get_connection() as connection:
            connection.execute("""
                INSERT INTO users (username, password_hash)
                VALUES (?, ?)
            """, (username, password_hash))

            connection.commit()

        return True

    except sqlite3.IntegrityError:
        return False


def get_user_by_username(username):
    """Find a user by username."""

    with get_connection() as connection:
        user = connection.execute("""
            SELECT *
            FROM users
            WHERE username = ?
        """, (username,)).fetchone()

    return dict(user) if user else None


# =========================================
# SAVE EVALUATION
# =========================================

def save_evaluation(
    question,
    ai_name,
    answer,
    scores,
    total_score,
    percentage
):
    """Save one AI assistant's evaluation."""

    if isinstance(scores, str):
        scores_json = scores
        try:
            parsed_scores = json.loads(scores)
        except json.JSONDecodeError:
            parsed_scores = {}
    else:
        parsed_scores = scores
        scores_json = json.dumps(scores)

    maximum_score = len(parsed_scores) * 5

    if maximum_score == 0:
        maximum_score = 40

    with get_connection() as connection:
        connection.execute("""
            INSERT INTO evaluations (
                question, ai_name, answer, scores,
                total_score, maximum_score, percentage
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            question,
            ai_name,
            str(answer),
            scores_json,
            int(total_score),
            maximum_score,
            float(percentage)
        ))

        connection.commit()

    print(f"Saved evaluation for {ai_name}.")


# =========================================
# GET ALL EVALUATION HISTORY
# =========================================

def get_evaluation_history():

    with get_connection() as connection:
        rows = connection.execute("""
            SELECT *
            FROM evaluations
            ORDER BY created_at DESC, id DESC
        """).fetchall()

    results = []

    for row in rows:
        item = dict(row)

        try:
            item["scores"] = json.loads(item["scores"])
        except (json.JSONDecodeError, TypeError):
            pass

        results.append(item)

    return results


# =========================================
# GET HISTORY FOR ONE AI
# =========================================

def get_ai_history(ai_name):

    with get_connection() as connection:
        rows = connection.execute("""
            SELECT *
            FROM evaluations
            WHERE ai_name = ?
            ORDER BY created_at DESC, id DESC
        """, (ai_name,)).fetchall()

    results = []

    for row in rows:
        item = dict(row)

        try:
            item["scores"] = json.loads(item["scores"])
        except (json.JSONDecodeError, TypeError):
            pass

        results.append(item)

    return results


# =========================================
# GET LATEST EVALUATION FOR EACH AI
# =========================================

def get_latest_evaluations():

    with get_connection() as connection:
        rows = connection.execute("""
            SELECT e.*
            FROM evaluations e
            INNER JOIN (
                SELECT ai_name, MAX(id) AS latest_id
                FROM evaluations
                GROUP BY ai_name
            ) latest
            ON e.id = latest.latest_id
            ORDER BY e.id DESC
        """).fetchall()

    results = []

    for row in rows:
        item = dict(row)

        try:
            item["scores"] = json.loads(item["scores"])
        except (json.JSONDecodeError, TypeError):
            pass

        results.append(item)

    return results


# =========================================
# TEST DATABASE
# =========================================

if __name__ == "__main__":
    init_db()

    history = get_evaluation_history()

    print("\nDatabase connection successful.")
    print(f"Total saved evaluation records: {len(history)}")

    with get_connection() as connection:
        users = connection.execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]

    print(f"Total registered users: {users}")
