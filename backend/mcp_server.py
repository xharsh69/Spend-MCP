import sys
from pathlib import Path

# Add the project root to Python's module search path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from mcp.server.fastmcp import FastMCP
from backend.database import init_db
from backend import services


mcp = FastMCP("Spend-MCP")

# Initialize the shared database
init_db()


# -----------------------------
# CATEGORY TOOLS
# -----------------------------

@mcp.tool()
def create_category(name: str) -> dict:
    """Create a new expense category."""

    return services.create_category(name)


@mcp.tool()
def list_categories() -> list:
    """List all categories and their subcategories."""

    return services.list_categories()


@mcp.tool()
def create_subcategory(category_id: int, name: str) -> dict:
    """Create a subcategory under an existing category."""

    return services.create_subcategory(category_id, name)


# -----------------------------
# EXPENSE TOOLS
# -----------------------------

@mcp.tool()
def add_expense(
    amount: float,
    category_id: int,
    description: str,
    expense_date: str,
    subcategory_id: int = 0,
    payment_method: str = "Unknown",
    notes: str = ""
) -> dict:
    """
    Record a personal expense.

    Amount is in INR.
    Use category and subcategory IDs from list_categories.
    Date format: YYYY-MM-DD.
    Use subcategory_id=0 when no subcategory applies.
    """

    return services.add_expense(
        amount=amount,
        category_id=category_id,
        subcategory_id=subcategory_id or None,
        description=description,
        expense_date=expense_date,
        payment_method=payment_method,
        notes=notes
    )


@mcp.tool()
def get_expenses(
    start_date: str = "",
    end_date: str = "",
    category_id: int = 0,
    subcategory_id: int = 0,
    limit: int = 50
) -> dict:
    """Retrieve expenses using date, category and subcategory filters."""

    return services.get_expenses(
        start_date=start_date or None,
        end_date=end_date or None,
        category_id=category_id or None,
        subcategory_id=subcategory_id or None,
        limit=limit
    )


@mcp.tool()
def search_expenses(keyword: str, limit: int = 50) -> dict:
    """Search expenses by description, category or subcategory."""

    return services.search_expenses(keyword, limit)


@mcp.tool()
def get_spending_summary(
    start_date: str,
    end_date: str
) -> dict:
    """Calculate total spending and average transaction amount."""

    return services.spending_summary(start_date, end_date)


@mcp.tool()
def get_category_summary(
    start_date: str,
    end_date: str
) -> dict:
    """Get expense totals grouped by category and subcategory."""

    return services.category_summary(start_date, end_date)


@mcp.tool()
def delete_expense(expense_id: int, confirm: bool = False) -> dict:
    """
    Delete an expense.

    Only execute the deletion when the user explicitly confirms it.
    """

    if not confirm:
        return {
            "success": False,
            "message": "Deletion requires explicit user confirmation."
        }

    return services.delete_expense(expense_id)


# -----------------------------
# START MCP SERVER
# -----------------------------

if __name__ == "__main__":
    mcp.run(transport="http")
