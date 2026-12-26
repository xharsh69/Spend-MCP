
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from .database import get_db


# -----------------------------
# VALIDATION
# -----------------------------

def validate_amount(amount):
    try:
        value = Decimal(str(amount))
    except (InvalidOperation, ValueError):
        raise ValueError("Invalid expense amount.")

    if not value.is_finite() or value <= 0:
        raise ValueError("Amount must be greater than zero.")

    if value.as_tuple().exponent < -2:
        raise ValueError("Maximum two decimal places allowed.")

    return int(value * 100)


def validate_date(value):
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise ValueError("Date must be YYYY-MM-DD.")


def validate_text(value, field, maximum=200):
    value = value.strip()
    if not value or len(value) > maximum:
        raise ValueError(f"Invalid {field}.")
    return value


def format_expense(row):
    item = dict(row)
    item["amount"] = f"{item.pop('amount_paise') / 100:.2f}"
    item["currency"] = "INR"
    return item


# -----------------------------
# CATEGORIES
# -----------------------------

def create_category(name):
    name = validate_text(name, "category", 50)

    try:
        with get_db() as conn:
            cursor = conn.execute(
                "INSERT INTO categories (name) VALUES (?)",
                (name,)
            )
            category_id = cursor.lastrowid

        return {
            "success": True,
            "id": category_id,
            "name": name
        }

    except Exception as exc:
        if "UNIQUE constraint failed" in str(exc):
            raise ValueError("Category already exists.")
        raise


def list_categories():
    with get_db() as conn:
        rows = conn.execute("""
            SELECT
                c.id,
                c.name,
                COALESCE(
                    json_group_array(
                        CASE WHEN s.id IS NOT NULL
                        THEN json_object(
                            'id', s.id,
                            'name', s.name
                        )
                        END
                    ),
                    '[]'
                ) AS subcategories
            FROM categories c
            LEFT JOIN subcategories s
                ON s.category_id = c.id
            GROUP BY c.id
            ORDER BY c.name
        """).fetchall()

    import json

    return [
        {
            "id": row["id"],
            "name": row["name"],
            "subcategories": [
                item for item in json.loads(row["subcategories"])
                if item is not None
            ]
        }
        for row in rows
    ]


# -----------------------------
# SUBCATEGORIES
# -----------------------------

def create_subcategory(category_id, name):
    name = validate_text(name, "subcategory", 50)

    with get_db() as conn:
        category = conn.execute(
            "SELECT id FROM categories WHERE id = ?",
            (category_id,)
        ).fetchone()

        if not category:
            raise ValueError("Category not found.")

        try:
            cursor = conn.execute("""
                INSERT INTO subcategories (category_id, name)
                VALUES (?, ?)
            """, (category_id, name))

            subcategory_id = cursor.lastrowid

        except Exception as exc:
            if "UNIQUE constraint failed" in str(exc):
                raise ValueError("Subcategory already exists.")
            raise

    return {
        "success": True,
        "id": subcategory_id,
        "category_id": category_id,
        "name": name
    }


# -----------------------------
# ADD EXPENSE
# -----------------------------

def add_expense(
    amount,
    category_id,
    description,
    expense_date,
    subcategory_id=None,
    payment_method="Unknown",
    notes=""
):
    paise = validate_amount(amount)
    expense_date = validate_date(expense_date)
    description = validate_text(description, "description")
    payment_method = payment_method.strip()
    notes = notes.strip()

    if len(payment_method) > 50 or len(notes) > 500:
        raise ValueError("Payment method or notes too long.")

    with get_db() as conn:

        category = conn.execute(
            "SELECT id, name FROM categories WHERE id = ?",
            (category_id,)
        ).fetchone()

        if not category:
            raise ValueError("Category not found.")

        subcategory_name = None

        if subcategory_id is not None:
            subcategory = conn.execute("""
                SELECT id, name
                FROM subcategories
                WHERE id = ? AND category_id = ?
            """, (subcategory_id, category_id)).fetchone()

            if not subcategory:
                raise ValueError(
                    "Subcategory does not belong to this category."
                )

            subcategory_name = subcategory["name"]

        cursor = conn.execute("""
            INSERT INTO expenses (
                amount_paise,
                category_id,
                subcategory_id,
                description,
                expense_date,
                payment_method,
                notes,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            paise,
            category_id,
            subcategory_id,
            description,
            expense_date,
            payment_method,
            notes,
            datetime.now().astimezone().isoformat()
        ))

        expense_id = cursor.lastrowid

    return {
        "success": True,
        "expense_id": expense_id,
        "amount": f"{paise / 100:.2f}",
        "category": category["name"],
        "subcategory": subcategory_name,
        "date": expense_date
    }


# -----------------------------
# GET EXPENSES
# -----------------------------

def get_expenses(
    start_date=None,
    end_date=None,
    category_id=None,
    subcategory_id=None,
    limit=50
):
    if not 1 <= limit <= 500:
        raise ValueError("Limit must be between 1 and 500.")

    start = validate_date(start_date) if start_date else None
    end = validate_date(end_date) if end_date else None

    if start and end and start > end:
        raise ValueError("Invalid date range.")

    query = """
        SELECT
            e.*,
            c.name AS category,
            s.name AS subcategory
        FROM expenses e
        JOIN categories c ON c.id = e.category_id
        LEFT JOIN subcategories s ON s.id = e.subcategory_id
        WHERE 1=1
    """

    params = []

    if start:
        query += " AND e.expense_date >= ?"
        params.append(start)

    if end:
        query += " AND e.expense_date <= ?"
        params.append(end)

    if category_id is not None:
        query += " AND e.category_id = ?"
        params.append(category_id)

    if subcategory_id is not None:
        query += " AND e.subcategory_id = ?"
        params.append(subcategory_id)

    query += " ORDER BY e.expense_date DESC, e.id DESC LIMIT ?"
    params.append(limit)

    with get_db() as conn:
        rows = conn.execute(query, params).fetchall()

    return {
        "count": len(rows),
        "expenses": [format_expense(row) for row in rows]
    }


# -----------------------------
# SEARCH EXPENSES
# -----------------------------

def search_expenses(keyword, limit=50):
    keyword = validate_text(keyword, "keyword", 100)

    if not 1 <= limit <= 500:
        raise ValueError("Invalid limit.")

    pattern = f"%{keyword}%"

    with get_db() as conn:
        rows = conn.execute("""
            SELECT
                e.*,
                c.name AS category,
                s.name AS subcategory
            FROM expenses e
            JOIN categories c ON c.id = e.category_id
            LEFT JOIN subcategories s ON s.id = e.subcategory_id
            WHERE e.description LIKE ? COLLATE NOCASE
               OR e.notes LIKE ? COLLATE NOCASE
               OR c.name LIKE ? COLLATE NOCASE
               OR s.name LIKE ? COLLATE NOCASE
            ORDER BY e.expense_date DESC
            LIMIT ?
        """, (pattern, pattern, pattern, pattern, limit)).fetchall()

    return {
        "keyword": keyword,
        "count": len(rows),
        "expenses": [format_expense(row) for row in rows]
    }


# -----------------------------
# SPENDING SUMMARY
# -----------------------------

def spending_summary(start_date, end_date):
    start = validate_date(start_date)
    end = validate_date(end_date)

    if start > end:
        raise ValueError("Invalid date range.")

    with get_db() as conn:
        row = conn.execute("""
            SELECT
                COALESCE(SUM(amount_paise), 0) AS total,
                COUNT(*) AS transactions,
                COALESCE(AVG(amount_paise), 0) AS average
            FROM expenses
            WHERE expense_date BETWEEN ? AND ?
        """, (start, end)).fetchone()

    return {
        "start_date": start,
        "end_date": end,
        "total_spent": f"{row['total'] / 100:.2f}",
        "transactions": row["transactions"],
        "average_transaction": f"{row['average'] / 100:.2f}",
        "currency": "INR"
    }


# -----------------------------
# CATEGORY SUMMARY
# -----------------------------

def category_summary(start_date, end_date):
    start = validate_date(start_date)
    end = validate_date(end_date)

    if start > end:
        raise ValueError("Invalid date range.")

    with get_db() as conn:
        rows = conn.execute("""
            SELECT
                c.name AS category,
                COALESCE(s.name, 'Unspecified') AS subcategory,
                SUM(e.amount_paise) AS total,
                COUNT(*) AS transactions
            FROM expenses e
            JOIN categories c ON c.id = e.category_id
            LEFT JOIN subcategories s ON s.id = e.subcategory_id
            WHERE e.expense_date BETWEEN ? AND ?
            GROUP BY c.id, s.id
            ORDER BY total DESC
        """, (start, end)).fetchall()

    return {
        "breakdown": [
            {
                "category": row["category"],
                "subcategory": row["subcategory"],
                "total": f"{row['total'] / 100:.2f}",
                "transactions": row["transactions"]
            }
            for row in rows
        ],
        "currency": "INR"
    }


# -----------------------------
# DELETE EXPENSE
# -----------------------------

def delete_expense(expense_id):
    if expense_id <= 0:
        raise ValueError("Invalid expense ID.")

    with get_db() as conn:
        cursor = conn.execute(
            "DELETE FROM expenses WHERE id = ?",
            (expense_id,)
        )

    if cursor.rowcount == 0:
        raise ValueError("Expense not found.")

    return {"success": True, "deleted_id": expense_id}
