
import sqlite3
from pathlib import Path
from statistics import mean, pstdev

db_path = Path(__file__).resolve().parent / "research_assistant.db"

connection = sqlite3.connect(db_path)
connection.row_factory = sqlite3.Row

rows = connection.execute("""
    SELECT id, ai_name, total_score, maximum_score,
           percentage, created_at
    FROM evaluations
    ORDER BY id ASC
""").fetchall()

connection.close()

print("=" * 60)
print("AI RESEARCH ASSISTANT - COMBINED DATABASE ANALYSIS")
print("=" * 60)
print(f"Total records: {len(rows)}")

# Combine provider names regardless of capitalization
providers = {}

for row in rows:
    name = row["ai_name"].strip().casefold()
    providers.setdefault(name, []).append(row)

print("\nCOMBINED STATISTICS BY PROVIDER")
print("-" * 60)

for name, records in sorted(providers.items()):
    scores = [float(r["percentage"]) for r in records]

    print(f"\nProvider: {name.title()}")
    print(f"Records: {len(scores)}")
    print(f"Average: {mean(scores):.2f}%")
    print(f"Highest: {max(scores):.2f}%")
    print(f"Lowest: {min(scores):.2f}%")
    print(f"Range: {max(scores) - min(scores):.2f} percentage points")
    print(f"Population standard deviation: {pstdev(scores):.2f}")

overall_average = mean(
    float(row["percentage"]) for row in rows
) if rows else 0

print("\n" + "=" * 60)
print(f"Overall average across all records: {overall_average:.2f}%")
print("=" * 60)
