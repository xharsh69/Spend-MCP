import sqlite3
import os
from pathlib import Path

# Cloud-compatible database directory
DB_DIR = Path(os.getenv("SPEND_DATA_DIR", "/tmp/spend-mcp-data"))
DB_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DB_DIR / "expenses.db"



def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_db() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE COLLATE NOCASE
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS subcategories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category_id INTEGER NOT NULL,
                name TEXT NOT NULL COLLATE NOCASE,

                FOREIGN KEY (category_id)
                    REFERENCES categories(id)
                    ON DELETE RESTRICT,

                UNIQUE(category_id, name)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount_paise INTEGER NOT NULL CHECK(amount_paise > 0),
                category_id INTEGER NOT NULL,
                subcategory_id INTEGER,
                description TEXT NOT NULL,
                expense_date TEXT NOT NULL,
                payment_method TEXT DEFAULT 'Unknown',
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL,

                FOREIGN KEY (category_id)
                    REFERENCES categories(id)
                    ON DELETE RESTRICT,

                FOREIGN KEY (subcategory_id)
                    REFERENCES subcategories(id)
                    ON DELETE RESTRICT
            )
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_expense_date
            ON expenses(expense_date)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_expense_category
            ON expenses(category_id)
        """)

        default_categories = {
            "Food": ["Breakfast", "Lunch", "Dinner", "Snacks"],
            "Transport": ["Petrol", "Bus", "Metro", "Cab"],
            "Shopping": ["Clothes", "Electronics", "Accessories"],
            "Bills": ["Electricity", "Internet", "Mobile"],
            "Education": ["Courses", "Books", "Fees"],
            "Entertainment": ["Movies", "Games", "Subscriptions"],
            "Groceries": ["Vegetables", "Fruits", "Household"],
            "Health": ["Medicine", "Doctor", "Fitness"],
            "Travel": ["Hotel", "Tickets", "Other"],
            "Rent": ["House Rent", "Other"],
            "Other": ["Miscellaneous"]
        }

        for category_name, subcategories in default_categories.items():

            conn.execute(
                "INSERT OR IGNORE INTO categories (name) VALUES (?)",
                (category_name,)
            )

            category = conn.execute(
                "SELECT id FROM categories WHERE name = ?",
                (category_name,)
            ).fetchone()

            for subcategory_name in subcategories:
                conn.execute("""
                    INSERT OR IGNORE INTO subcategories
                    (category_id, name)
                    VALUES (?, ?)
                """, (category["id"], subcategory_name))


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
